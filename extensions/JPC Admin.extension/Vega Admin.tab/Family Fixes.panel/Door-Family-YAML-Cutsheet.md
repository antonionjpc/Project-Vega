# Doors

User guide for JPC Revit door families, including common use for typical projects and how to edit and adapt for less common situations.

- **Part 1 — Common Use**: what you need to know to read, place, and schedule doors correctly.
- **Part 2 — Editing**: what you need to know before opening the Family Editor.

---

## Part 1 — Common Use

### Door Anatomy

A door family is a **host** family (placed in a wall) comprised of several **nested** sub-component families — one each for the frame, door panel, hardware, swing or slide direction symbol, and ADA approach-clearances. Each nested family resides within the host door, maintained and loaded from H:\\Revit Library\01_Components\08-DR_Doors\<subfolder>. The primary difference between door families and their family **types** is determined by the particular combination of nested parts they contain and the specific **parameter values** associated with a given type.


For a door to display properly in views, counted in schedules, and host a tag it must contain all five of the nested sub-components. Additionally, there is a narrow range of nested families (and family types) that can work together for any given door. These factors strictly control the way each door has been assembled and largely determine the manner in which they can be used efficiently.

Under most circumstances changing the nested sub-component a particular type parameter points to is unnecessary and will likely render the family unusable without additional steps. Some notable exceptions:

1. The nested hardware can be changed in the type properties.

2. The swing orientation can be changed in the type properties. 

    ***In both cases the type name should also be updated to reflect the revised hardware and/or swing.***

3. The ADA approach clearance can be changed in the instance properties.



***instance parameters***



![Door family system overview](images/door-family-system-overview.svg)























Each nested component is driven by a single `Family : Type` parameter on the host. All five must be loaded into the host family before they can be referenced.

"Changing the door" almost always means changing which nested family a parameter points to, not editing the host family directly.



### Naming, at a glance

Each door **type** name follows this pattern:

`<Family Code>_<Panel Description> <Configuration>-<Width>"x<Height>" [<Rating>]`

Example: `1FP-1-1.1_Flush Panel Single Opening+Sidelite Lever-36"x96" 20MIN RATED`

### What each nested parameter controls

| Parameter | What it controls | Example value |
| --- | --- | --- |
| Door Panel | Which door-leaf family is used (flush wood, full glass, etc.) | `'08_DR-FP-1 : 08_DR-FP-1'` |
| Door Frame | Which frame profile family is used | `'08_DR-FR-1.1 : 08_DR-FR-1.1'` |
| Door Hardware | Which hardware set is shown and scheduled | `'08_DR-HW-1.1 : 08_DR-HW-1.1'` |
| Door Swing | Which swing symbol displays in plan | `'08_DR-SW-1.1 : 90 Deg'` |
| ADA Clearance | Which approach-clearance annotation family is used | `'08_DR-ADA-1 : Latch Approach'` |

Each value is written as `'Family Name : Type Name'`. Both halves must exactly match a family and type already loaded into the host — Revit looks them up by name, not by guessing.

### Type Coding

| Parameter | Locked value |
| --- | --- |
| Frame Type | `FR-1.1` |
| Panel Type | `PL-1.1` |
| Hardware Type | `HW-1.1` |

### Common fields on every type

- **Dimensions** — Width, Height, Rough Width, Rough Height, Thickness, Width_Left Side (sidelite width).
- **Wall fit** — Wall Offset Left, Wall Offset Right, Trim Width.
- **Swing/clearance** — 3D Swing, Latch/Front/Hinge Approach (DR CLR).
- **Materials and Finishes** — Glazing Finish, Hardware Finish, Panel Finish, Frame Finish.
- **Identity Data** — Description, Fire Rating, Manufacturer, Assembly Code, Keynote, Cost, Model, Type Comments.
- **Energy/IFC** — Visual Light Transmittance, Solar Heat Gain Coefficient, Thermal Resistance (R), Heat Transfer Coefficient (U), Operation, Export Type to IFC As.
- **Read-only (reporting)** — Jamb Depth is measured from a wall's thickness and drives several dimension parameters to remain parametric; do not type a value into it.

### ADA approach clearances

The ADA clearance family is a nested annotation instance, 3D modleled geometry — it shows the required maneuvering clearance zone in plan view only (Exit and Coordination plan view templates by default). It is driven by the **ADA Clearance** parameter the same way the swing symbol is driven by **Door Swing**. Types available correspond to ANSI/ADA clearance configurations (latch approach, hinge approach, front approach — each for push and pull).

Do not delete or override the ADA instance in individual placements. If a door is exempt from ADA requirements, set the parameter to the `None` type rather than removing the nested family.

---

## Part 2 — Editing

### How a nested family's parameters connect to the host

There are two separate mechanisms which can be easy to mix up:

1. **Which nested family loads** — the five parameters above each point to a `Family : Type` pair.
2. **Whether a value on that nested instance is driven by the host** — this only happens if someone deliberately "associates" a nested parameter to the matching parameter of the host, from inside the host family editor (select the nested instance → click the small button next to the parameter value → **Associate Family Parameter**).

![Door family parameter association](images/door-family-parameter-association.svg)

If a nested family's parameter is **not** associated this way, editing the host parameter of the same name (if one even exists) will not affect the nested instance. Open the nested family directly from the host door instead.

### Type vs. instance parameters

- **Type parameter** — shared by every door placed using that exact type. Change it once and it updates every placed instance of that type. Most dimensions (Width, Height, Thickness) are type parameters.
- **Instance parameter** — can differ for each placed door even within the same type. Approach clearances, 3D Swing, and the Frame/Panel/Hardware Type text codes are instance parameters so schedules can report per-door values without forcing a new type.

Check the `instance:` flag in an exported config, or the small icon next to a parameter in the Family Types dialog, to confirm which kind you are editing.

### Detail Level (Coarse / Medium / Fine)

Each nested instance carries its own **Visibility Settings** (right-click the geometry in the host family editor → Visibility Settings) declaring what it is capable of showing at each detail level:

- **Coarse** — simplified panel outline only; hardware and glazing bars hidden.
- **Medium** — panel lines and mullions added.
- **Fine** — full detail, including hardware profiles and glazing frames.

Actual detail level shown in a project view is controlled by the **View Template** assigned to that view — not by per-view overrides. If hardware or glazing is missing or cluttered, check the View Template first rather than overriding the view directly.

### Family subcategory assignments

All geometry inside a family must be assigned to a **subcategory** (Family Category and Parameters dialog, or per-solid Properties > Subcategory). Subcategories are what allow line weight, color, and visibility to be controlled independently per view. Required assignments for this family set:

- **Panel** — the door leaf geometry (flush or glazed).
- **Frame / Mullion** — frame profile and any glazing mullions.
- **Glass** — glazing lites (distinct line weight and pattern).
- **Hardware** — lockset/lever geometry, typically hidden at Coarse detail.

As with Detail Level, line weight and visibility per subcategory come from the global Object Styles, which are further refined in some View Template Visibility/Graphics Override settings. Assign the correct subcategory in the family; incorrect line weight, line type, or other graphics conventions should be resolved globally for the project, rather than overriding view-by-view.

### Before you swap one nested family for another

Swapping a flush panel for a full-glass panel is usually **not** a simple one-parameter edit. The replacement family must share the same reference plane structure as the original, or Revit will report broken dimensions after the swap.

![Door family swap check](images/door-family-swap-check.svg)

**Pre-swap checklist:**

1. Open the old and new families side by side.
2. Run **List Reference Planes** on each (tool included in this panel).
3. Confirm all named reference planes match in name and role.
4. Only then update the parameter and import the config.

If the reference planes do not align, fix the new family first.

**Also check for ADA clearance compatibility.** Different swing configurations require different ADA clearance types. When swapping a panel that changes the swing direction or latch side, update the ADA Clearance parameter type to match the new approach condition.

### Watch out for

- **Fire Rating on glazed doors** — a full-glass or full-lite door cannot carry the same fire rating as a solid panel door unless it uses specifically listed fire-rated glazing. Verify with the specs before copying a `20 MIN` type to a glass door.
- **Unused parameterss** — Function, Wall Closure, Analytic Construction, or Define Thermal Properties By are generally unused, however they are built-in and cannot be removed.
- **ADA clearance type mismatch** — latch-approach and hinge-approach clearances are not interchangeable. Always verify the ADA Clearance parameter type after any swing-side or configuration change.

---

## Reference

### Tools in this panel

- **Import Family Config** — applies a saved `.yaml` config to the door family you have open.
- **Export Family Config** — saves the current family's config for review, audit, or reuse.
- **List Reference Planes** — compares two families' reference planes before swapping a nested family.


