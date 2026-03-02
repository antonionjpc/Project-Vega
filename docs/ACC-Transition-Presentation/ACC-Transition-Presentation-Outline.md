# ACC + Revit 2025 Transition: 45‑Minute Presentation Outline

## Overview

- Audience: Architects and Interior Designers (project teams + leads)
- Duration: ~45 minutes (+ optional 10-minute buffer/Q&A)
- Goals:
  - Clarify what changed moving from BIM 360 + Revit 2022 to ACC + Revit 2025
  - Establish new standards for folders, permissions, and model publishing
  - Demonstrate day-to-day workflows and common pitfalls to avoid
  - Provide a clear upgrade/migration playbook and support channels
- Success Criteria:
  - Teams can create/open cloud models in ACC and publish correctly
  - Teams understand Design Collaboration (packages/consume) and can effectively use change visualization (including when/how to set up useful watch groups)
  - Interiors teams know how to manage materials, images, and finish schedules in ACC
  - Reduced rework: links, coordinates, and issues managed consistently
  - Teams can recognize opportunities for Bridge (inter-project/account sharing) and identify scenarios where bridging improves collaboration outcomes
  - Awareness-only: Teams can identify when Model Coordination and Issues may be encountered (e.g., contractor-led DB/CM projects) and engage appropriately without changing internal workflows

## Presentation Structure

- Section breaks: Visual dividers added before each major topic to aid pacing and navigation.
- Slide numbers: Enabled and styled as gray, bold 16pt text in the bottom-right to aid time management.
- Image placeholders: Structured image grids and boxes included to organize and plan visual content; captions centered below each image in 8pt bold black.

## Agenda (Timed)

1) Welcome & Context — 5 min
2) ACC vs BIM 360: What’s Different — 10 min
3) Revit 2025 Upgrade Approach — 8 min
4) Daily Workflows in ACC — 12 min
5) Governance & Quality — 5 min
6) Q&A + Next Steps — 5 min

Section Breaks: 01 Context • 02 Differences • 03 Standards • 04 Upgrade • 05 Workflows • 06 External Awareness • 07 Bridge • 08 Success Criteria • 09 Governance • 10 Demo • 11 Next Steps • 12 Q&A

---

## 1) Welcome & Context (5 min)

- Why We Moved:
  - Platform alignment: ACC = unified Docs, Design Collaboration, Issues, Model Coordination
  - Improved permissioning, sharing (Bridge), and coordination workflows
  - Long-term support on Revit 2025; performance and cloud reliability
- What This Means Day-to-Day:
  - Cloud Worksharing via ACC projects (not Desktop Connector for workshared models)
  - Standardized folder structure and publish sets
  - Clear package/consume discipline across teams
- Slides:
  - Title: “From BIM 360 + Revit 2022 to ACC + Revit 2025”
  - Value Slide: Benefits snapshot (permissions, coordination, sharing)
- Key Takeaways:
  - ACC is our single source of truth (Docs + Design Collaboration)
  - The upgrade unlocks better collaboration and governance

## 2) ACC vs BIM 360: What’s Different (10 min)

- Terminology Map:
  - BIM 360 Docs → ACC Docs
  - Design Collaboration (same concept, improved UX)
  - Bridge (emphasis): inter-project/account sharing for cross-team collaboration
  - Model Coordination (awareness): contractor-led on some DB/CM projects
- Project Structure & Roles:
  - Standard ACC Docs folders (firm practice):
    - Architectural: default firm folder where primary “TI” working model is workshared
      - Links: used when firm (JPC) owns linked core/shell/envelope models
      - Consumed: contains consumed models from other teams; preferred path for linking other team models
    - Construction: GC or construction teams
      - Consumed: contains consumed models from other teams; preferred path for linking other team models
    - MEP: or separate Mechanical, Plumbing, Electrical if required by project
      - Consumed: contains consumed models from other teams; preferred path for linking other team models
    - Structural: Structural engineers
      - Consumed: contains consumed models from other teams; preferred path for linking other team models
    - Shared: inherited by Managed Sharing workflow; DO NOT USE
  - Role-based permissions: Authoring teams, reviewers, external partners
  - Do not workshare through Desktop Connector; use Revit Cloud Worksharing
- Modules in Use:
  - Docs: files, versions, reviews, transmittals
  - Design Collaboration: teams, packages, consume workflows; strong emphasis on change visualization and watch groups
  - Bridge: inter-project/account sharing; recognize when bridging accelerates collaboration and data flow
  - Model Coordination (awareness): not part of our typical internal workflow; on DB/CM projects, contractors may run preliminary clash detection and quality checks
  - Issues (awareness): not integrated into our standard internal workflow; may be encountered as contractor-managed issues on some projects
- Slides:
  - “ACC Modules We Use” (Docs, Design Collaboration, Model Coordination, Issues)
  - “Folder & Permissions Standards”
- Demo (short):
  - Show ACC project home, folders, members/roles
- Key Takeaways:
  - ACC’s structure enables predictable collaboration and auditability
  - Use Cloud Models/Manage Cloud Models to participate in Design Collaboration
  - Identify when Bridge can improve collaboration across projects/accounts
  - Use change visualization and watch groups before consuming packages

## 3) Revit 2025 Upgrade Approach (8 min)

- Versioning & Migration:
  - Upgrade path: 2022 → 2025 requires open/detach and audit (no backsave)
  - Plan by discipline: set freeze date, archive 2022, upgrade windows
- Upgrade Steps (per model):
  - Detach from central, audit, purge unused (if applicable), fix warnings
  - Save as new 2025 central in ACC Docs (approved folder)
  - Recreate worksets if needed; confirm model health and warnings budget
- Links & Coordinates:
  - Convert file links to cloud links where appropriate
  - Validate shared coordinates; publish correct set and origin reference
  - Use publish sets for what downstream teams consume
- Content & Templates:
  - Confirm Revit 2025 templates and content paths
  - Verify materials/images paths; store textures and boards in Docs
- Slides:
  - “Upgrade Workflow Checklist”
  - “Links & Coordinates: Dos and Don’ts”
- Key Takeaways:
  - Treat upgrade as a controlled change with checklists
  - Publish sets and coordinate validation reduce downstream rework

## 4) Daily Workflows in ACC (12 min)

- Authoring & Cloud Models:
  - Create cloud model (Manage Cloud Models), enable worksharing
  - Save location: WIP; team members synchronize to central as usual
- Design Collaboration:
  - Teams publish and create packages on milestones/sprints
  - Other teams review and consume packages; never link directly to WIP
  - Strong emphasis: Use change visualization to understand deltas before consume
  - Set up and maintain watch groups to monitor relevant changes
- Model Coordination:
  - Awareness-only: Model Coordination is not part of our typical internal workflow
  - On DB/CM-led projects, contractors may run preliminary clash detection and quality checks
  - Respond if requested; maintain package/consume discipline
- Issues & Reviews:
  - Awareness-only: Issues are not integrated into our internal workflow
  - If contractor posts issues, address via agreed process and communicate resolutions
  - Route submittals/reviews; track transmittals for external partners
- Interiors Focus:
  - Materials/images: store under Docs; validate references (no local-only paths)
  - Finish schedules: ensure published views/sheets in package sets
  - Linked consultant interiors models handled via consume; avoid direct WIP linking
- Slides:
  - “Design Collaboration: Package → Review → Consume (Change Visualization & Watch Groups)”
  - “Awareness: Model Coordination & Issues (External Contractor Workflows)”
  - “Interiors: Materials & Finish Schedules in ACC”
- Demo (short):
  - Publish set → Create Package → Consume; show a clash-to-issue workflow
- Key Takeaways:
  - Package discipline keeps teams synchronized
  - Coordination + Issues ties model quality to accountability

## 5) Governance & Quality (5 min)

- Standards:
  - Folder structure, naming conventions, permissions templates
  - Approved publish sets; milestone snapshots
  - Shared folder is inherited by Managed Sharing; DO NOT USE
- Model Health:
  - Warning thresholds, sync performance, view/element hygiene
  - Routine audits; leverage model health checks before packages
- Common Pitfalls:
  - Working in WIP across teams instead of consume
  - Desktop Connector misuse for worksharing
  - Broken links/materials due to local-only paths
- Slides:
  - “Governance Cheat Sheet”
  - “Top 5 Pitfalls and Fixes”
- Key Takeaways:
  - Standards + enforcement = predictable delivery
  - Prevention (checklists) > Cure (fire drills)

## 6) Q&A + Next Steps (5 min)

- Support Channels:
  - ACC project admins, BIM support, office hours
  - Quick reference guides and checklists (posted in Docs)
- Immediate Actions:
  - Confirm folder templates and permissions for active projects
  - Identify models due for upgrade; schedule windows
  - Adopt package cadence and coordination spaces
- Slides:
  - “What You Need to Do This Week”
  - “Where to Get Help”
- Key Takeaways:
  - Start with one pilot project for full ACC workflows
  - Share lessons learned back to the standards group

---

## Slide Inventory (Suggested)

1. Title & Objectives
2. Why ACC + Revit 2025
3. ACC Modules Overview (Bridge emphasized)
4. Folder Structure & Permissions
5. Cloud Worksharing vs Desktop Connector
6. Upgrade Workflow Checklist (2022 → 2025)
7. Links & Coordinates (Best Practices)
8. Design Collaboration Lifecycle (Package/Consume + Change Visualization & Watch Groups)
9. Bridge Use Cases & Scenarios (When to Bridge and why)
10. Awareness: Model Coordination & Issues (Contractor-led)
11. Interiors: Materials, Images, Finish Schedules
12. Governance Cheat Sheet
13. Top 5 Pitfalls and Fixes
14. Next Steps & Support

Visual Planning Slides:

- Section Break templates (with numbering)
- Image Grid Placeholders (2×2) with captions
- Screenshot templates (inline and background image)

## Live Demo Moments (Optional, short)

- ACC Project Tour: Folders, Roles, Permissions (2–3 min)
- Design Collaboration: Publish → Package → Consume (4–5 min)
- Model Coordination: Clash to Issue (3–4 min)

## Handouts & Aids

- One-page Upgrade Checklist (model, links, coordinates, publish sets)
- Package/Consume Quick Guide (with screenshots)
- Interiors Reference Paths Guide (materials/images best practices)
- Governance Cheat Sheet (folders, names, permissions)

## Risks & Mitigations (for presenter notes)

- Risk: Teams keep linking to WIP
  - Mitigation: Enforce consume-only policy; monitor via reviews
- Risk: Broken textures/materials
  - Mitigation: ACC-based texture library; pre-flight path checks
- Risk: Coordinates drift
  - Mitigation: Coordinate steward; lock and validate before packages

## Appendix (Glossary)

- ACC Docs: Document management in Autodesk Construction Cloud
- Design Collaboration: Team packages for controlled sharing
- Model Coordination: Automated clash detection on published sets
- Package: Snapshot of a team’s shared deliverables for others to consume
- Consume: Accepting another team’s package into your shared set
- Bridge: Controlled sharing across projects/accounts
