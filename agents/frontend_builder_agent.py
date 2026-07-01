import json
import urllib.parse
import shutil
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
from core.errors import ComponentValidationError, TemplateBuildError
from core.file_manager import load_artifact, save_site_file
from core.template_validator import validate_page_templates

COMPONENTS_DIR = Path("components")
THEMES_DIR = Path("themes")
TEMPLATES_DIR = Path("templates")
STYLES_DIR = Path("styles")

DESIGN_SYSTEM_FILES = [
    "styles/design-system/variables.css",
    "styles/design-system/typography.css",
    "styles/design-system/spacing.css",
    "styles/design-system/buttons.css",
    "styles/design-system/cards.css",
    "styles/design-system/forms.css",
    "styles/design-system/utilities.css",
    "styles/design-system/animations.css",
]


class FrontendBuilderAgent:
    def run(self):
        page_spec = load_artifact("page_spec.json")
        content = load_artifact("content.json")
        branding = self._load_branding()
        self._ensure_placeholder_asset()

        # Pre-render template validation: catch syntax errors and missing templates early
        template_issues = validate_page_templates(page_spec)
        blocking = [i for i in template_issues if i.is_blocking()]
        if blocking:
            raise TemplateBuildError(blocking)
        # Schema-compat warnings are non-blocking; print them
        for issue in template_issues:
            if not issue.is_blocking():
                print(f"  [FrontendBuilder] WARNING (schema_compat) {issue.component}: {issue.message}")

        theme_name = page_spec.get("theme", "minimal_light")
        pages = page_spec.get("pages", [])
        page_assets = page_spec.get("assets", {})

        theme_data = self._load_theme(theme_name)

        # CSS cascade: theme vars → branding override → design tokens → design system → component CSS
        css_parts = []

        theme_vars_path = THEMES_DIR / theme_name / "variables.css"
        if theme_vars_path.exists():
            css_parts.append(f"/* ===== THEME: {theme_name} ===== */")
            css_parts.append(theme_vars_path.read_text(encoding="utf-8"))

        override_css = self._build_branding_override(branding)
        if override_css:
            css_parts.append("/* ===== BRANDING OVERRIDE ===== */")
            css_parts.append(override_css)

        token_css = self._build_design_token_override(branding.get("visual_identity") or {})
        if token_css:
            css_parts.append("/* ===== DESIGN TOKENS ===== */")
            css_parts.append(token_css)

        for ds_file in DESIGN_SYSTEM_FILES:
            ds_path = Path(ds_file)
            if ds_path.exists():
                label = ds_path.stem.upper()
                css_parts.append(f"/* ===== DESIGN SYSTEM: {label} ===== */")
                css_parts.append(ds_path.read_text(encoding="utf-8"))

        if not pages:
            print("  [FrontendBuilder] No pages in page_spec.json")
            return

        page = pages[0]
        sections = page.get("sections", [])

        seen_components = set()
        for section in sections:
            comp_type = section.get("type")
            comp_name = section.get("component")
            key = f"{comp_type}/{comp_name}"
            if key not in seen_components:
                seen_components.add(key)
                css_path = COMPONENTS_DIR / comp_type / comp_name / "component.css"
                if css_path.exists():
                    css_parts.append(f"/* ===== COMPONENT: {key} ===== */")
                    css_parts.append(css_path.read_text(encoding="utf-8"))

        # Render each section HTML
        sections_html = []
        body_index = 0  # for alternating data-bg (skip navbar)
        for section in sections:
            comp_type = section.get("type")
            comp_name = section.get("component")
            data = section.get("data", {})
            section_id = section.get("id")

            # Add data-bg attribute for alternating section backgrounds
            data_bg = ""
            if comp_type not in ("navbar", "footer", "hero"):
                data_bg = "alt" if body_index % 2 == 0 else "base"
                body_index += 1

            template_path = COMPONENTS_DIR / comp_type / comp_name
            if not template_path.exists():
                print(f"  [FrontendBuilder] WARNING: Component not found: {comp_type}/{comp_name}")
                continue

            env = Environment(
                loader=FileSystemLoader(str(template_path)),
                autoescape=select_autoescape(["html"]),
            )
            env.filters["urlencode"] = urllib.parse.quote_plus

            self._validate_component_data(data, comp_type, comp_name)

            try:
                tmpl = env.get_template("component.html.j2")
                html = tmpl.render(data=data, section_id=section_id, data_bg=data_bg)
                # Inject data-bg attribute into the root element
                if data_bg and html.strip().startswith("<section"):
                    html = html.replace("<section ", f'<section data-bg="{data_bg}" ', 1)
                sections_html.append(html)
            except Exception as e:
                print(f"  [FrontendBuilder] ERROR rendering {comp_type}/{comp_name}: {e}")

        # Render base HTML template
        base_env = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=select_autoescape(["html"]),
        )
        base_tmpl = base_env.get_template("base.html.j2")
        html_out = base_tmpl.render(
            site_title=content.get("site_title", "Mi Sitio"),
            meta_description=content.get("meta_description", ""),
            google_fonts=theme_data.get("google_fonts", "Open+Sans:wght@400;600;700"),
            theme_accent=branding.get("accent_color") or "#ff6b35",
            favicon_url=page_assets.get("favicon", ""),
            sections_html=sections_html,
        )

        save_site_file("index.html", html_out)
        save_site_file("styles.css", "\n\n".join(css_parts))
        save_site_file("script.js", self._generate_js(content))

    def _load_theme(self, theme_name: str) -> dict:
        theme_json = THEMES_DIR / theme_name / "theme.json"
        if theme_json.exists():
            return json.loads(theme_json.read_text(encoding="utf-8"))
        return {}

    def _load_branding(self) -> dict:
        try:
            return load_artifact("branding.json")
        except FileNotFoundError:
            return {}

    def _hex_to_rgb(self, hex_color: str) -> tuple:
        h = hex_color.lstrip("#")
        if len(h) != 6:
            return None, None, None
        try:
            return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        except ValueError:
            return None, None, None

    def _darken(self, hex_color: str, factor: float) -> str:
        r, g, b = self._hex_to_rgb(hex_color)
        if r is None:
            return hex_color
        r = max(0, int(r * (1 - factor)))
        g = max(0, int(g * (1 - factor)))
        b = max(0, int(b * (1 - factor)))
        return f"#{r:02x}{g:02x}{b:02x}"

    def _build_branding_override(self, branding: dict) -> str:
        if not branding:
            return ""
        overrides = {}
        primary = branding.get("primary_color", "")
        accent = branding.get("accent_color", "")
        bg = branding.get("background_color", "")
        text = branding.get("text_color", "")
        font_h = branding.get("font_heading", "")
        font_b = branding.get("font_body", "")
        if primary:
            overrides["--color-heading"] = primary
        if accent:
            overrides["--color-accent"] = accent
            overrides["--color-accent-hover"] = self._darken(accent, 0.15)
            r, g, b = self._hex_to_rgb(accent)
            if r is not None:
                overrides["--color-accent-rgb"] = f"{r}, {g}, {b}"
                overrides["--color-accent-shadow"] = f"rgba({r},{g},{b},0.3)"
        if bg:
            overrides["--color-bg"] = bg
        if text:
            overrides["--color-text"] = text
        if font_h:
            overrides["--font-heading"] = f"'{font_h}', sans-serif"
        if font_b:
            overrides["--font-body"] = f"'{font_b}', sans-serif"
        if not overrides:
            return ""
        lines = [":root {"]
        for var, value in overrides.items():
            lines.append(f"  {var}: {value};")
        lines.append("}")
        return "\n".join(lines)

    def _build_design_token_override(self, visual_identity: dict) -> str:
        """Generate CSS Design Token variables from the resolved visual_identity block."""
        if not visual_identity:
            return ""

        def _val(prop: str) -> str:
            entry = visual_identity.get(prop)
            if isinstance(entry, dict):
                return entry.get("value", "")
            return ""

        tokens: dict[str, str] = {}

        # Corner radius tokens
        cr = _val("corner_radius")
        radius_map = {
            "sharp": {"--vi-radius-card": "0", "--vi-radius-button": "0", "--vi-radius-input": "0"},
            "soft": {"--vi-radius-card": "4px", "--vi-radius-button": "4px", "--vi-radius-input": "3px"},
            "rounded": {"--vi-radius-card": "12px", "--vi-radius-button": "8px", "--vi-radius-input": "6px"},
            "pill": {"--vi-radius-card": "12px", "--vi-radius-button": "9999px", "--vi-radius-input": "9999px"},
        }
        tokens.update(radius_map.get(cr, {}))

        # Shadow tokens
        sh = _val("shadow_style")
        shadow_map = {
            "minimal": {"--vi-shadow-card": "none", "--vi-shadow-button": "none"},
            "subtle": {"--vi-shadow-card": "0 1px 3px rgba(0,0,0,0.08)", "--vi-shadow-button": "none"},
            "soft": {"--vi-shadow-card": "0 4px 12px rgba(0,0,0,0.08)", "--vi-shadow-button": "0 2px 6px rgba(0,0,0,0.1)"},
            "elevated": {"--vi-shadow-card": "0 8px 24px rgba(0,0,0,0.12)", "--vi-shadow-button": "0 4px 12px rgba(0,0,0,0.15)"},
            "dramatic": {"--vi-shadow-card": "0 16px 48px rgba(0,0,0,0.2)", "--vi-shadow-button": "0 8px 24px rgba(0,0,0,0.2)"},
        }
        tokens.update(shadow_map.get(sh, {}))

        # Spacing tokens
        sp = _val("spacing")
        spacing_map = {
            "compact": {"--vi-section-padding": "48px", "--vi-space-unit": "6px"},
            "comfortable": {"--vi-section-padding": "80px", "--vi-space-unit": "8px"},
            "airy": {"--vi-section-padding": "100px", "--vi-space-unit": "10px"},
            "generous": {"--vi-section-padding": "120px", "--vi-space-unit": "12px"},
            "spacious": {"--vi-section-padding": "140px", "--vi-space-unit": "14px"},
        }
        tokens.update(spacing_map.get(sp, {}))

        # Animation tokens
        anim = _val("animation_level")
        anim_map = {
            "none": {"--vi-transition-fast": "0ms", "--vi-transition-base": "0ms", "--vi-animation-on": "0"},
            "low": {"--vi-transition-fast": "100ms", "--vi-transition-base": "150ms", "--vi-animation-on": "1"},
            "medium": {"--vi-transition-fast": "150ms", "--vi-transition-base": "250ms", "--vi-animation-on": "1"},
            "high": {"--vi-transition-fast": "200ms", "--vi-transition-base": "350ms", "--vi-animation-on": "1"},
        }
        tokens.update(anim_map.get(anim, {}))

        if not tokens:
            return ""
        lines = [":root {"]
        for var, value in tokens.items():
            lines.append(f"  {var}: {value};")
        lines.append("}")
        return "\n".join(lines)

    def _validate_component_data(self, data: dict, comp_type: str, comp_name: str) -> None:
        schema_path = COMPONENTS_DIR / comp_type / comp_name / "schema.json"
        if not schema_path.exists():
            print(f"  [FrontendBuilder] WARNING: No schema.json for {comp_type}/{comp_name}")
            return
        try:
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
        except Exception:
            print(f"  [FrontendBuilder] WARNING: Could not parse schema.json for {comp_type}/{comp_name}")
            return
        fields = schema.get("fields", {})
        for field_name, field_spec in fields.items():
            required = field_spec.get("required", False)
            field_type = field_spec.get("type")
            value = data.get(field_name)
            if required and value is None:
                raise ComponentValidationError(
                    component=f"{comp_type}/{comp_name}",
                    field=field_name,
                    reason="required field is missing",
                )
            if value is not None and field_type == "array" and not isinstance(value, list):
                raise ComponentValidationError(
                    component=f"{comp_type}/{comp_name}",
                    field=field_name,
                    reason=f"expected array, got {type(value).__name__}",
                )

    def _ensure_placeholder_asset(self):
        source = Path("assets/placeholder.svg")
        try:
            from core.workspace_context import get_active_workspace
            dest_dir = get_active_workspace().site_output_path / "assets"
        except Exception:
            dest_dir = Path("output/site/assets")
        if source.exists():
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest_dir / "placeholder.svg")

    def _generate_js(self, content: dict) -> str:
        whatsapp = content.get("whatsapp_number", "")
        return f"""\
// Footer year
document.querySelectorAll(".js-year").forEach(el => {{ el.textContent = new Date().getFullYear(); }});
const yearEl = document.getElementById("footerYear");
if (yearEl) yearEl.textContent = new Date().getFullYear();

// Navbar scroll effect — works for all navbar variants
const navbars = document.querySelectorAll("nav");
window.addEventListener("scroll", () => {{
  navbars.forEach(nav => nav.classList.toggle("scrolled", window.scrollY > 50));
}}, {{ passive: true }});

// Mobile menu toggle — works across all navbar variants
document.querySelectorAll([
  ".navbar__toggle",
  ".navbar-simple__toggle",
  ".navbar-cta__toggle",
  ".navbar-sticky__toggle",
  ".navbar-center__toggle",
  ".navbar-transparent__toggle",
  "#navToggle",
].join(",")).forEach(toggle => {{
  toggle.addEventListener("click", () => {{
    const expanded = toggle.getAttribute("aria-expanded") === "true";
    toggle.setAttribute("aria-expanded", !expanded);
    // Find sibling menu
    const menus = toggle.parentElement.querySelectorAll([
      ".navbar__menu",
      ".navbar-simple__links",
      ".navbar-cta__links",
      ".navbar-sticky__links",
      ".navbar-center__links",
      ".navbar-transparent__links",
      "#navMenu",
    ].join(","));
    menus.forEach(menu => menu.classList.toggle("is-open", !expanded));
  }});
}});

// Smooth scroll for anchor links
document.addEventListener("click", (e) => {{
  const link = e.target.closest("a[href^='#']");
  if (!link) return;
  const targetId = link.getAttribute("href").slice(1);
  if (!targetId) return;
  const target = document.getElementById(targetId);
  if (!target) return;
  e.preventDefault();
  target.scrollIntoView({{ behavior: "smooth", block: "start" }});
  // Close any open menus
  document.querySelectorAll(".is-open, .open").forEach(el => el.classList.remove("is-open", "open"));
  document.querySelectorAll("[aria-expanded='true']").forEach(el => el.setAttribute("aria-expanded", "false"));
}});

// Active nav link highlighting on scroll
const pageSections = document.querySelectorAll("section[id]");
const allNavLinks = document.querySelectorAll("a[href^='#']");
if (pageSections.length && allNavLinks.length) {{
  const observer = new IntersectionObserver(entries => {{
    entries.forEach(entry => {{
      if (entry.isIntersecting) {{
        allNavLinks.forEach(l => {{
          l.classList.toggle("active", l.getAttribute("href") === "#" + entry.target.id);
        }});
      }}
    }});
  }}, {{ rootMargin: "-20% 0px -75% 0px" }});
  pageSections.forEach(s => observer.observe(s));
}}

// Scroll-reveal animation
const revealEls = document.querySelectorAll(".reveal");
if (revealEls.length) {{
  const revealObserver = new IntersectionObserver(entries => {{
    entries.forEach(entry => {{
      if (entry.isIntersecting) {{
        entry.target.classList.add("is-visible");
        revealObserver.unobserve(entry.target);
      }}
    }});
  }}, {{ threshold: 0.1, rootMargin: "0px 0px -40px 0px" }});
  revealEls.forEach(el => revealObserver.observe(el));
}}

// WhatsApp floating button
{f'const wa = document.createElement("a"); wa.href = "https://wa.me/{whatsapp}"; wa.className = "wa-float"; wa.setAttribute("target", "_blank"); wa.setAttribute("rel", "noopener"); wa.setAttribute("aria-label", "WhatsApp"); wa.textContent = "💬"; document.body.appendChild(wa);' if whatsapp else ''}
"""
