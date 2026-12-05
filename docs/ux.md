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
