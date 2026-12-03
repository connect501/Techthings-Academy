# Techthings Odoo Academy (Odoo 20 Theme Addon)

Plug-and-play Odoo 20 Website & eLearning theme repository containing the `theme_techthings_academy` addon.

## Quick Setup (Odoo 20 / Odoo.sh)

### Option 1: Git Clone into Any Odoo 20 Server
```bash
git clone https://github.com/connect501/Techthings-Academy.git
```
Add the cloned `Techthings-Academy` directory to `addons_path` in your `odoo.conf` (or copy the inner `theme_techthings_academy` folder into your existing `custom_addons/`), then restart Odoo 20.

### Option 2: Odoo.sh
Connect this repository directly in Odoo.sh. The `theme_techthings_academy/` addon is automatically detected at the repository root.

### Installing into Your Database
- **CLI (recommended for fresh databases):**
  ```bash
  python odoo-bin -c odoo.conf -d <your_database> -i theme_techthings_academy --stop-after-init
  ```
- **Odoo UI:** Enable Developer Mode -> **Apps -> Update Apps List**, then go to **Website -> Configuration -> Settings -> Pick a Theme** (`/odoo/action-205`) and activate **Techthings Odoo Academy Theme**.

## Dynamic Course & Section Controls
- Manage custom course categories/tabs under **eLearning -> Configuration -> Academy Sections** (`academy.course.section`).
- On **eLearning -> Courses** (List View or each course's **Academy Display** tab), toggle **Show on Homepage**, **Show in Courses Catalog**, and assign courses to one or more **Academy Categories / Sections** dynamically without editing code.
