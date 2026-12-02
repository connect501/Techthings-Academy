# Techthings Odoo Academy Theme (`theme_techthings_academy`)

Official Odoo 20 Website & eLearning theme addon for **Techthings Odoo Academy** (`techthings.it`).

## Key Features
- **Brand Identity**: Strict Techthings palette (`#F4A030`, `#E08616`, `#FCD400`, `#F8D02C`, `#1E2125`, `#111315`, `#FFFFFF`) paired with **Caveat** display headings and **Inter** body typography, plus hand-drawn brush/underline accents.
- **Website Editor Ready**: Non-destructive Odoo header enhancement compatible with Odoo Header Templates (Default, Boxed Pill, Alignment, Colors), `.oe_structure` dropzone regions across Home, Courses, About, Enroll/Register, Contact Us, and Footer.
- **Odoo eLearning (`website_slides`) Integration**: Branded course overview, 8 complete multi-module mastery outlines synced into `slide.channel` / `slide.slide`, sidebar tuition card with Mobile Money (MTN MoMo / Airtel Money) & Visa/Card payment options, and direct online enrollment links.
- **Interactive UX**: Live header category & keyword course search (`/academy/search`), responsive navigation & mobile drawer, interactive instructor switcher, bidirectional scroll reveal animations (`IntersectionObserver`, disabled automatically inside Website Editor and `prefers-reduced-motion`), and AJAX cohort/newsletter registration forms.

## Installation
1. Place `theme_techthings_academy` in your Odoo `addons_path`.
2. Ensure `website` and `website_slides` are available.
3. Install or upgrade the module:
   ```bash
   python odoo-bin -c odoo.conf -d <database> -u theme_techthings_academy
   ```

## License
LGPL-3
