# UX Guidelines

## 1. Product Character

A purpose-built, visually polished workspace for desktop, tablet and phone. UI changes happen in code, composed from
reusable primitives.

## 2. Navigation

- Navigation follows workflows, not one entry per content type.
- Planned pages: Inbox, Task Tracker, Focus, Weekly Planner, Full Focus workflow, Knowledge Hub, Team Management,
  Scratchpad and Area pages.
- A selected Area can include its descendants. Specific Areas may have their own coded views.
- The home page is undecided: compare a `Today` dashboard with a `Workspace` portal on a working prototype.

## 3. Editing and Saving

- Visual block editor with slash commands (`/`) and Markdown typing shortcuts; users never need to edit Markdown source.
- Basic formatting, links with site favicons, images, attachments and code blocks.
- Later: Mermaid render/edit and `.drawio` previews linked to the externally edited file. No embedded database views.
- Autosave shows Saving / Saved / Failed.
- On conflict, keep the local draft and offer in-app comparison and merge, never manual file repair.

## 4. Tasks and Attention

- Priority (`Low / Normal / High / Critical`) is not a daily focus indicator.
- Deadline, intended day, day preference and `flagged` are visibly distinct.
- Today items have a green cue, overdue items red, others neutral. Completed tasks are never shown as overdue.
- Follow-ups appear in Focus labelled as "check progress", not "perform task".
- Views can include completed tasks; archived items are hidden by default.

## 5. Responsive Behavior

Mobile layouts are designed for the phone, not shrunk from desktop. The PWA is online only. The mobile navigation
pattern is open.

## 6. Inbox and Scratchpad

- Inbox has a capture box, a quick-add row for a task or note, and one list of items awaiting review. Each item has a
  text label for its type. Items expand in place to edit, delete or, for captures, promote into several items.
- A failed capture or promotion keeps the typed text and the panel open, with an error message.
- Scratchpad states are shown as text with a symbol: saved, unsaved, saving, not saved (retrying) and changed elsewhere.
- Tasks lists open tasks with filters for status and priority and a switch to include completed ones. Focus lists
  overdue, due today, scheduled today and flagged tasks. Every state is a text label; red and green only reinforce it.
- Navigation is a sidebar from tablet width (brand, four workflow links with icons, system status and a light/dark theme
  switch) and an icon tab bar at the bottom on phones. The theme follows the system setting until switched.
- Lists are rounded cards with hairline-separated rows. State is shown as pills with a text label and, where useful, an
  icon: type, status, priority and the Overdue, Due today, Scheduled today and Flagged cues. Filters are toggle chips
  with a check mark when active. Every page starts with a title, a one-line subtitle and a count.

## 7. Sidebar Footer, Status and Version

- The sidebar footer sits under a divider. It holds the health badge ("System OK", "Checking…" or "Backend
  unavailable"), which opens the Status page; below it, centered, the running version as `git describe` prints it
  (`v0.3.0`, `v0.3.0-12-g1a2b3c4`, `v0.3.0-12-g1a2b3c4-dirty` or `1a2b3c4` without tags) with a dotted underline; and
  the theme menu.
- On phones there is no sidebar: the top bar shows a compact health badge, which opens the Status page, and the theme
  menu. The Status page shows the connection state and the version.
- Clicking the version opens the dialog "What's new": the project's `CHANGELOG.md`, newest first, each release with its
  date (`YYYY-MM-DD`) and its entries grouped as Added, Changed, Fixed and so on. The section of the running version
  carries the badge "Your version"; for builds after the latest release it is **Unreleased** ("Changes since the latest
  release."). The list scrolls inside the dialog; entries support `code` spans only. Without a changelog the dialog says
  "No changelog is available for this build."; a failed load shows the reason and "Try again".

## 8. Themes

- The theme menu offers Light, Dark and System; System is the default and follows the operating system, also while the
  page is open. An explicit choice is remembered in the browser. The menu closes after a choice.
- Both themes are first-class. Use semantic design tokens (`background`, `muted`, `status-*`, ...) and never
  per-component hard-coded colors.

## 9. Status Colors

| Meaning        | Token            | Used for                                       |
| -------------- | ---------------- | ---------------------------------------------- |
| green          | `status-success` | saved, System OK, Today cues, done, Task label |
| amber          | `status-warning` | Capture label, Flagged, conflict               |
| red            | `status-danger`  | errors, Overdue, failed save                   |
| blue           | `status-info`    | in progress, saving, "Your version"            |
| gray (neutral) | `muted`          | unknown, not started, informational            |

A color never carries meaning alone: every state has a text label and, where useful, an icon (pills in `Badge`).

## 10. Loading, Empty and Error States

- Lists show skeleton rows while loading (announced as "Loading"), never a blank page.
- An empty list says why and what to do ("Nothing to review.", "No tasks match.").
- A failed load shows the reason in an alert with "Try again"; content already on screen is kept. A failed save keeps
  the user's input in place and says what was not saved.
- The UI never claims a save that did not happen (non-functional requirement 3.1).

## 11. Accessibility and Interaction

- Controls are reachable and operable with the keyboard, with visible focus states.
- Icon-only buttons have an accessible name ("Theme", "System status").
- No essential information appears only on hover.
- Touch targets are usable on a phone; the tab bar items span a quarter of the width each.

## 12. UI Component Direction

Prefer shadcn/ui primitives (`ui/`): Button, Badge, Dialog, Dropdown Menu, Skeleton and field components so far; add
more through the shadcn CLI when a page needs them, and keep the generated files unmodified where possible. Icons come
from Lucide only. Do not add a second component library without a concrete need.

Dates of tasks and releases are written as `YYYY-MM-DD`; the Focus page subtitle uses the browser's locale.
