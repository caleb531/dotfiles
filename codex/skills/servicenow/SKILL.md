---
name: servicenow
description: Investigate, configure, and make focused changes in the ServiceNow UI, especially Employee Center and Service Portal pages, themes, widgets, navigation, taxonomy, and records in scoped applications and update sets.
---

# ServiceNow

## Overview

Keep Employee Center and Service Portal implementations easy to maintain,
configure, and deploy. Build on out-of-box (OOB) functionality and the native
ServiceNow and Bootstrap primitives already in use. Make the smallest change
that fully delivers the requested behavior.

## General principles

- **Respect the task's boundaries.** Use the requested instance and authorized
  tools. Treat investigations and proposals as read-only unless the user also
  authorizes edits. Ask before changing anything outside the agreed scope,
  including records in another application, shared records that affect other
  portals, or cross-scope privileges.
- **Start with what is already in place.** For changes, inspect existing
  configuration and record relationships before adding code or records. Find
  the existing source for shared values and rules before defining new ones.
  Reuse that source when it serves the same purpose. Change only the fields
  and records the request requires. Consider where a page,
  theme, or widget is shared when deciding whether to reuse or clone it.
  Follow explicit user choices and call out any defaults they override.
- **Verify and report what matters for the task.** Support findings with
  evidence. For edits, check the requested result and affected behavior.
  Summarize material changes, approved scope expansions, and any gaps in
  verification.

## Investigating a defect

Reproduce the issue from the affected user's view and trace it to the
controlling widget, setting, route, dependency, or permission. Compare the
same user, item, or record across portals when it helps explain the issue.
Impersonate only with authorization. Check ACLs and domain separation when
relevant to the behavior.

## Changing widgets or themes

Check instance options, wrappers, portal settings, and existing dependencies.
Preserve features controlled by settings such as Quick Start Configuration.
Change client or server scripts only when the requested behavior requires it.
Follow the project's existing naming conventions for additions.

## Writing portal markup or CSS

- Use semantic Bootstrap 3 markup and the portal's existing grid, components,
  and classes. When OOB widgets use different markup for the same component,
  use stable selectors to share styling. Keep `sys_id` values out of selectors.
  For example, use Bootstrap's `.panel` class for new panels. If an OOB widget
  uses a different class, give it the same theme-driven background, border,
  and shadow so changing the theme updates both panels.
- Before writing styles, inspect the active theme, portal overrides, and
  existing components. Check the rendered markup and compiled CSS to see
  which styles and ServiceNow or Bootstrap Sass variables apply. Use shared
  variables for spacing (e.g. `$sp-*`), colors, typography, and other theme
  values whenever a variable serves the intended design purpose. Check each
  value in a shorthand declaration separately. Use a literal only when no
  shared variable serves that purpose.
  When a widget needs its own overridable value, define a widget-specific
  Sass variable with `!default` near the top of its stylesheet. Organize
  substantial stylesheets by component.
- The portal record's CSS field is reserved for Sass variable assignments.
  Never add or recommend CSS rules in that field. Put shared rules in a
  theme CSS Include and widget-specific rules in the widget's stylesheet.
- Verify that the chosen variables resolve as intended in the target portal.
  Check affected desktop and mobile layouts, shared components, and relevant
  states such as loading, keyboard focus, hover, and open menus.

## Referencing records in code

Prefer existing reference fields, widget options, and supported configuration.
Avoid hardcoded `sys_id` values except as an absolute last resort and with prior approval. In the final report, say where it was added and why a configurable reference was insufficient.

## Changing taxonomy or navigation

Organize topics around the actual catalog and knowledge content. Check how the
change affects Advanced Portal Navigation and connected content, then verify
what appears in the portal. Identify any required Global associations and get
approval before editing those outside the agreed scope.

## Saving instance changes or preparing deployment

Before saving, verify the instance, active application scope, and intended
update set. After editing, review the captured records and identify those that
need to move together. Include catalog records, cross-scope privileges, system
properties, and other dependencies only when the requested change requires
them. Report required records or deployment steps outside the update set.

## Answering release- or product-dependent questions

Verify claims about features, widgets, and configuration records against
current ServiceNow documentation and evidence from the target instance where
available. Account for the release, product tier, and installed plugins that
affect the answer.
