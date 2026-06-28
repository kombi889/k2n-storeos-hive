# Agent Guidelines for K2N StoreOS

This document specifies the rules and workflows for AI agents working on the **K2N StoreOS** project.

---

## 1. Development Log Instructions

Whenever the user asks to "record a development log" or "write a dev log" (개발 노트 기록), the agent must create a new markdown log file detailing the changes.

### A. Directory Layout
Dev logs must be organized by **Year** and **Month** inside the `docs/dev-logs` folder:
- **Path**: `storeos/docs/dev-logs/[YYYY]/[MM]/`
- **Example**: `storeos/docs/dev-logs/2026/06/`

### B. Filename Format
File names must strictly follow the hyphenated date-and-title structure:
- **Format**: `[YYYY]-[MM]-[DD]-[dasherized-task-title].md`
- **Example**: `2026-06-28-init-django-flutter-scaffolding.md`

### C. Formatting Template
Each log must be formatted using the template defined in `storeos/docs/dev-logs/template.md`. Do not omit key sections like "Verification" or "Major Changes".
