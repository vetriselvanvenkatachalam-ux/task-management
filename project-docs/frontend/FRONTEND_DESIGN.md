# Frontend Design
Stack: React + Vite, React Router, Axios, TanStack Query, React Hook Form, Zod, Tailwind CSS, Vitest, Testing Library and Playwright.
Screens: login/register, dashboard, projects, project details, Kanban board, task detail/edit, team, activity, profile/settings.
Components: AppShell, Sidebar, Header, ProtectedRoute, ProjectCard, TaskBoard, TaskColumn, TaskCard, TaskForm, CommentList, ActivityFeed, FilterBar.
TanStack Query owns server state; component state owns transient UI. Invalidate affected task/project/dashboard queries after mutations. Implement loading, empty, error and forbidden states.
