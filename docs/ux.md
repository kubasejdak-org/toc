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
