import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { api } from "./api/client";
import { useAuth } from "./auth/AuthContext";
import { apiErrorMessage } from "./utils/apiErrors";

const STATUSES = ["TODO", "IN_PROGRESS", "IN_REVIEW", "DONE"];
const PRIORITIES = ["LOW", "MEDIUM", "HIGH", "URGENT"];
const errorText = (error) => apiErrorMessage(error);

export default function App() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [projectForm, setProjectForm] = useState(false);
  const [projectName, setProjectName] = useState("");
  const [projectDescription, setProjectDescription] = useState("");
  const [editingProject, setEditingProject] = useState(null);
  const [editProjectName, setEditProjectName] = useState("");
  const [editProjectDescription, setEditProjectDescription] = useState("");
  const [taskProject, setTaskProject] = useState("");
  const [taskForm, setTaskForm] = useState(false);
  const [editingTask, setEditingTask] = useState(null);
  const [taskTitle, setTaskTitle] = useState("");
  const [taskDescription, setTaskDescription] = useState("");
  const [taskStatus, setTaskStatus] = useState("TODO");
  const [taskPriority, setTaskPriority] = useState("MEDIUM");
  const [taskAssignee, setTaskAssignee] = useState("");
  const [taskDue, setTaskDue] = useState("");
  const [activeTask, setActiveTask] = useState(null);
  const [activeProject, setActiveProject] = useState(null);
  const [memberEmail, setMemberEmail] = useState("");
  const [memberRole, setMemberRole] = useState("MEMBER");
  const [commentBody, setCommentBody] = useState("");
  const [editingCommentId, setEditingCommentId] = useState(null);
  const [editingCommentBody, setEditingCommentBody] = useState("");
  const [editingLabelId, setEditingLabelId] = useState(null);
  const [editingLabelName, setEditingLabelName] = useState("");
  const [editingLabelColor, setEditingLabelColor] = useState("#64748b");
  const [labelName, setLabelName] = useState("");
  const [labelColor, setLabelColor] = useState("#64748b");
  const [notice, setNotice] = useState("");

  const projectsQuery = useQuery({ queryKey: ["projects"], queryFn: async () => (await api.get("/api/v1/projects")).data });
  const projects = projectsQuery.data || [];
  const tasksQuery = useQuery({
    queryKey: ["tasks", projects.map(p=>p.id)],
    queryFn: async () => (await Promise.all(projects.map(p => api.get(`/api/v1/projects/${p.id}/tasks`).then(r=>r.data)))).flat(),
    enabled: projectsQuery.isSuccess,
  });
  const tasks = tasksQuery.data || [];
  const activityQuery = useQuery({
    queryKey: ["activity", projects.map(p=>p.id)],
    queryFn: async () => (await Promise.all(projects.map(p => api.get(`/api/v1/projects/${p.id}/activity?limit=30`).then(r => r.data)))).flat().sort((a,b)=>new Date(b.occurred_at)-new Date(a.occurred_at)).slice(0,50),
    enabled: projectsQuery.isSuccess && projects.length > 0,
  });
  const commentsQuery = useQuery({ queryKey: ["comments", activeTask?.id], queryFn: async () => (await api.get(`/api/v1/tasks/${activeTask.id}/comments`)).data, enabled: Boolean(activeTask) });
  const labelsQuery = useQuery({ queryKey: ["labels", activeTask?.project_id], queryFn: async () => (await api.get(`/api/v1/projects/${activeTask.project_id}/labels`)).data, enabled: Boolean(activeTask) });
  const taskLabelsQuery = useQuery({ queryKey: ["task-labels", activeTask?.id], queryFn: async () => (await api.get(`/api/v1/tasks/${activeTask.id}/labels`)).data, enabled: Boolean(activeTask) });
  const taskProjectMembersQuery = useQuery({ queryKey: ["project-members", activeTask?.project_id], queryFn: async () => (await api.get(`/api/v1/projects/${activeTask.project_id}/members`)).data, enabled: Boolean(activeTask) });
  const membersQuery = useQuery({ queryKey: ["project-members", activeProject?.id], queryFn: async () => (await api.get(`/api/v1/projects/${activeProject.id}/members`)).data, enabled: Boolean(activeProject) });

  const refresh = async (projectId) => {
    await qc.invalidateQueries({ queryKey: ["projects"] });
    await qc.invalidateQueries({ queryKey: ["tasks"] });
    if (projectId) await qc.invalidateQueries({ queryKey: ["labels", projectId] });
  };
  const createProject = useMutation({ mutationFn: async () => (await api.post("/api/v1/projects", { name: projectName.trim(), description: projectDescription.trim() || null })).data, onSuccess: async () => { setProjectName(""); setProjectDescription(""); setProjectForm(false); setNotice("Project created."); await refresh(); }, onError: e=>setNotice(errorText(e)) });
  const updateProject = useMutation({ mutationFn: async changes => (await api.patch(`/api/v1/projects/${editingProject.id}`, changes)).data, onSuccess: async () => { setEditingProject(null); setNotice("Project updated."); await refresh(); }, onError: e=>setNotice(errorText(e)) });
  const archiveProject = useMutation({ mutationFn: async project => (await api.patch(`/api/v1/projects/${project.id}`, { is_archived: !project.is_archived })).data, onSuccess: async project => { setNotice(project.is_archived ? "Project archived. Existing data is preserved; task changes are disabled." : "Project restored."); await refresh(); }, onError: e=>setNotice(errorText(e)) });
  const deleteProject = useMutation({ mutationFn: async project => api.delete(`/api/v1/projects/${project.id}`), onSuccess: async () => { setNotice("Project permanently deleted."); await refresh(); }, onError: e=>setNotice(errorText(e)) });
  const saveTask = useMutation({ mutationFn: async () => {
    const payload = { title: taskTitle.trim(), description: taskDescription.trim() || null, status: taskStatus, priority: taskPriority, assignee_id: taskAssignee ? Number(taskAssignee) : null, due_at: taskDue ? new Date(taskDue).toISOString() : null };
    if (editingTask) return (await api.patch(`/api/v1/tasks/${editingTask.id}`, payload)).data;
    return (await api.post("/api/v1/tasks", { ...payload, project_id: Number(taskProject) })).data;
  }, onSuccess: async () => { setTaskForm(false); setEditingTask(null); setNotice("Task saved."); await refresh(); }, onError: e=>setNotice(errorText(e)) });
  const deleteTask = useMutation({ mutationFn: async task => api.delete(`/api/v1/tasks/${task.id}`), onSuccess: async () => { setActiveTask(null); setNotice("Task deleted."); await refresh(); }, onError: e=>setNotice(errorText(e)) });
  const moveTask = useMutation({ mutationFn: async ({task,status}) => (await api.patch(`/api/v1/tasks/${task.id}`, { status })).data, onSuccess: async () => { setNotice("Task status updated."); await refresh(); }, onError: e=>setNotice(errorText(e)) });
  const addComment = useMutation({ mutationFn: async () => api.post(`/api/v1/tasks/${activeTask.id}/comments`, { body: commentBody.trim() }), onSuccess: async () => { setCommentBody(""); await qc.invalidateQueries({ queryKey: ["comments", activeTask?.id] }); }, onError: e=>setNotice(errorText(e)) });
  const updateComment = useMutation({ mutationFn: async ({commentId, body}) => api.patch(`/api/v1/comments/${commentId}`, { body }), onSuccess: async () => { setEditingCommentId(null); setEditingCommentBody(""); await qc.invalidateQueries({ queryKey: ["comments", activeTask?.id] }); }, onError: e=>setNotice(errorText(e)) });
  const deleteComment = useMutation({ mutationFn: async commentId => api.delete(`/api/v1/comments/${commentId}`), onSuccess: async () => { await qc.invalidateQueries({ queryKey: ["comments", activeTask?.id] }); }, onError: e=>setNotice(errorText(e)) });
  const addLabel = useMutation({ mutationFn: async () => api.post(`/api/v1/projects/${activeTask.project_id}/labels`, { name: labelName.trim(), color: labelColor }), onSuccess: async () => { setLabelName(""); await qc.invalidateQueries({ queryKey: ["labels", activeTask?.project_id] }); }, onError: e=>setNotice(errorText(e)) });
  const attachLabel = useMutation({ mutationFn: async labelId => api.post(`/api/v1/tasks/${activeTask.id}/labels/${labelId}`), onSuccess: async () => { await qc.invalidateQueries({ queryKey: ["task-labels", activeTask?.id] }); setNotice("Label attached."); }, onError: e=>setNotice(errorText(e)) });
  const detachLabel = useMutation({ mutationFn: async labelId => api.delete(`/api/v1/tasks/${activeTask.id}/labels/${labelId}`), onSuccess: async () => { await qc.invalidateQueries({ queryKey: ["task-labels", activeTask?.id] }); }, onError: e=>setNotice(errorText(e)) });
  const updateLabel = useMutation({ mutationFn: async ({labelId, name, color}) => api.patch(`/api/v1/labels/${labelId}`, { name, color }), onSuccess: async () => { setEditingLabelId(null); await qc.invalidateQueries({ queryKey: ["labels", activeTask?.project_id] }); await qc.invalidateQueries({ queryKey: ["task-labels", activeTask?.id] }); }, onError: e=>setNotice(errorText(e)) });
  const deleteLabel = useMutation({ mutationFn: async labelId => api.delete(`/api/v1/labels/${labelId}`), onSuccess: async () => { await qc.invalidateQueries({ queryKey: ["labels", activeTask?.project_id] }); await qc.invalidateQueries({ queryKey: ["task-labels", activeTask?.id] }); }, onError: e=>setNotice(errorText(e)) });
  const addMember = useMutation({ mutationFn: async () => api.post(`/api/v1/projects/${activeProject.id}/members`, { email: memberEmail.trim(), role: memberRole }), onSuccess: async () => { setMemberEmail(""); setMemberRole("MEMBER"); await qc.invalidateQueries({ queryKey: ["project-members", activeProject?.id] }); setNotice("Project member added."); }, onError: e=>setNotice(errorText(e)) });
  const updateMember = useMutation({ mutationFn: async ({memberId, role}) => api.patch(`/api/v1/projects/${activeProject.id}/members/${memberId}`, { role }), onSuccess: async () => { await qc.invalidateQueries({ queryKey: ["project-members", activeProject?.id] }); setNotice("Member role updated."); }, onError: e=>setNotice(errorText(e)) });
  const removeMember = useMutation({ mutationFn: async memberId => api.delete(`/api/v1/projects/${activeProject.id}/members/${memberId}`), onSuccess: async () => { await qc.invalidateQueries({ queryKey: ["project-members", activeProject?.id] }); setNotice("Project member removed."); }, onError: e=>setNotice(errorText(e)) });

  const projectNameById = useMemo(() => Object.fromEntries(projects.map(p=>[p.id,p.name])), [projects]);
  const counts = [tasks.length, tasks.filter(t=>t.status === "IN_PROGRESS").length, tasks.filter(t=>t.status === "DONE").length];
  const canManageMembers = Boolean(activeProject && (activeProject.owner_id === user?.id || (membersQuery.data || []).some(m => m.user_id === user?.id && ["ADMIN", "PROJECT_MANAGER"].includes(m.role))));
  const isProjectOwner = Boolean(activeProject && activeProject.owner_id === user?.id);
  const activeTaskProject = projects.find(project => project.id === activeTask?.project_id);
  const canManageTaskProject = Boolean(activeTask && (activeTaskProject?.owner_id === user?.id || (taskProjectMembersQuery.data || []).some(m => m.user_id === user?.id && ["ADMIN", "PROJECT_MANAGER"].includes(m.role))));
  function openNewTask(projectId = projects.find(project => !project.is_archived)?.id) {
    setEditingTask(null); setTaskProject(String(projectId || "")); setTaskTitle(""); setTaskDescription(""); setTaskStatus("TODO"); setTaskPriority("MEDIUM"); setTaskAssignee(""); setTaskDue(""); setTaskForm(true);
  }
  function openEditTask(task) {
    setEditingTask(task); setTaskProject(String(task.project_id)); setTaskTitle(task.title); setTaskDescription(task.description || ""); setTaskStatus(task.status); setTaskPriority(task.priority); setTaskAssignee(task.assignee_id ? String(task.assignee_id) : ""); setTaskDue(task.due_at ? task.due_at.slice(0,16) : ""); setTaskForm(true);
  }
  function signOut() { logout(); navigate("/login", { replace: true }); }
  function onDrop(event, status) { const id = Number(event.dataTransfer.getData("text/task-id")); const task = tasks.find(t=>t.id===id); if (task && task.status !== status) moveTask.mutate({task,status}); }

  return <main className="shell">
    <aside className="sidebar"><h2>TaskFlow</h2><nav><a className="active" href="#overview">Overview</a><a href="#board">My Tasks</a><a href="#projects">Projects</a></nav><button className="logout-button" onClick={signOut}>Sign out</button></aside>
    <section className="content" id="overview">
      <header><div><p className="eyebrow">WORKSPACE / OVERVIEW</p><h1>Task Management</h1><p className="welcome">Welcome, {user?.full_name}</p></div><span className="avatar">{user?.full_name?.[0]?.toUpperCase() || "U"}</span></header>
      {notice && <div className="notice" role="status">{notice}<button onClick={()=>setNotice("")}>Dismiss</button></div>}
      <p className="status">{projectsQuery.isError ? `Projects unavailable: ${errorText(projectsQuery.error)}` : "Your workspace is connected"}</p>
      <section className="stats">{["Total tasks", "In progress", "Completed"].map((x,i)=><article key={x}><small>{x}</small><strong>{tasksQuery.isLoading ? "…" : counts[i]}</strong><span>Across your projects</span></article>)}</section>

      <section id="projects" className="projects-section"><div className="board-head"><div><h2>Your projects</h2><p>Create and organize your workspaces</p></div><button className="primary-button compact" onClick={()=>setProjectForm(v=>!v)}>＋ New project</button></div>
        {projectForm && <form className="inline-form" onSubmit={e=>{e.preventDefault();createProject.mutate();}}><label>Project name<input required maxLength={160} value={projectName} onChange={e=>setProjectName(e.target.value)} /></label><label>Description<input value={projectDescription} onChange={e=>setProjectDescription(e.target.value)} /></label><div className="form-actions"><button className="primary-button compact" disabled={createProject.isPending}>Create project</button><button type="button" onClick={()=>setProjectForm(false)}>Cancel</button></div></form>}
        {projectsQuery.isLoading ? <p>Loading projects…</p> : projects.length ? <div className="project-list">{projects.map(p=><article className={`project-card ${p.is_archived ? "archived-project" : ""}`} key={p.id}><strong>{p.name} {p.is_archived && <span className="role-pill">ARCHIVED</span>}</strong><p>{p.description || "No description"}</p><small>{tasks.filter(t=>t.project_id===p.id).length} tasks</small><div className="project-actions">{!p.is_archived && <button className="text-button" onClick={()=>openNewTask(p.id)}>＋ Add task</button>}<button className="text-button" onClick={()=>{setActiveProject(p);setMemberEmail("");setMemberRole("MEMBER");}}>Members</button>{p.owner_id === user?.id && <><button className="text-button" onClick={()=>{setEditingProject(p);setEditProjectName(p.name);setEditProjectDescription(p.description || "");}}>Edit</button><button className="text-button" onClick={()=>archiveProject.mutate(p)}>{p.is_archived ? "Restore" : "Archive"}</button><button className="remove-member" onClick={()=>{if(window.confirm(`Permanently delete project ${p.name} and all its tasks, comments, labels and memberships? This cannot be undone.`))deleteProject.mutate(p);}}>Delete</button></>}</div></article>)}</div> : <p className="empty">No projects yet. Create your first project above.</p>}
      </section>

      <section className="activity-section"><div className="board-head"><div><h2>Recent activity</h2><p>Project and task events from the activity stream</p></div></div>
        {activityQuery.isLoading && <p>Loading activity…</p>}
        {activityQuery.isError && <p className="form-error">Activity feed unavailable: {errorText(activityQuery.error)}</p>}
        {activityQuery.data?.length ? <div className="activity-list">{activityQuery.data.map(event=><article className="activity-item" key={event.event_id}><span className="activity-dot"/><div><strong>{(event.event_type || "event").replaceAll(".", " ")}</strong><p>{event.payload?.title || event.payload?.name || `Project #${event.payload?.project_id ?? event.aggregate_id}`}</p><small>{projectNameById[event.payload?.project_id] || "Project"} · {event.occurred_at ? new Date(event.occurred_at).toLocaleString() : "Time unavailable"}</small></div></article>)}</div> : !activityQuery.isLoading && !activityQuery.isError && <p className="empty">No activity yet. Project and task changes will appear here after the outbox worker processes them.</p>}
      </section>

      <div id="board" className="board-head"><div><h2>Task board</h2><p>Drag tasks between columns to update their status</p></div><button className="primary-button compact" onClick={()=>openNewTask()} disabled={!projects.some(project => !project.is_archived)}>＋ New task</button></div>
      {tasksQuery.isError && <p className="form-error">Could not load tasks: {errorText(tasksQuery.error)}</p>}
      <section className="board">{STATUSES.map(status=><div className="column" key={status} onDragOver={e=>e.preventDefault()} onDrop={e=>onDrop(e,status)}><h3>{status.replaceAll("_"," ")} <span>{tasks.filter(t=>t.status===status).length}</span></h3>{tasks.filter(t=>t.status===status).map(task=><article className="task-card" key={task.id} draggable onDragStart={e=>e.dataTransfer.setData("text/task-id",String(task.id))} onClick={()=>setActiveTask(task)}><strong>{task.title}</strong><p>{task.description || "No description"}</p><div className="task-meta"><small>{task.priority} priority</small>{task.due_at && <small>Due {new Date(task.due_at).toLocaleDateString()}</small>}</div><small className="task-project">{projectNameById[task.project_id]}</small><button className="text-button" onClick={e=>{e.stopPropagation();openEditTask(task);}}>Edit</button></article>)}{!tasksQuery.isLoading && !tasks.some(t=>t.status===status) && <p className="empty">Drop tasks here or move a task into this column.</p>}</div>)}</section>
    </section>

    {editingProject && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setEditingProject(null);}}><form className="modal-card" onSubmit={e=>{e.preventDefault();updateProject.mutate({name:editProjectName.trim(),description:editProjectDescription.trim() || null});}}><div className="modal-title"><h2>Edit project</h2><button type="button" onClick={()=>setEditingProject(null)}>×</button></div><label>Project name<input required maxLength={160} value={editProjectName} onChange={e=>setEditProjectName(e.target.value)} /></label><label>Description<textarea rows="3" value={editProjectDescription} onChange={e=>setEditProjectDescription(e.target.value)} /></label><div className="form-actions"><button className="primary-button compact" disabled={updateProject.isPending}>Save project</button><button type="button" onClick={()=>setEditingProject(null)}>Cancel</button></div></form></div>}

    {activeProject && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setActiveProject(null);}}><section className="modal-card members-card"><div className="modal-title"><div><h2>Project members</h2><p className="detail-project">{activeProject.name}</p></div><button onClick={()=>setActiveProject(null)}>×</button></div>
      {membersQuery.isLoading && <p>Loading members…</p>}
      {membersQuery.isError && <p className="form-error">Could not load members: {errorText(membersQuery.error)}</p>}
      <div className="member-list">{membersQuery.data?.map(member=><article className="member-row" key={member.id}><div className="member-identity"><strong>{member.full_name}</strong><small>{member.email}</small></div>{member.user_id === activeProject.owner_id ? <span className="role-pill owner-role">OWNER</span> : isProjectOwner ? <select aria-label={`Role for ${member.email}`} value={member.role} onChange={e=>updateMember.mutate({memberId:member.id,role:e.target.value})}><option value="MEMBER">MEMBER</option><option value="PROJECT_MANAGER">PROJECT MANAGER</option></select> : <span className="role-pill">{member.role.replaceAll("_"," ")}</span>}{canManageMembers && member.user_id !== activeProject.owner_id && (isProjectOwner || member.role === "MEMBER") && <button className="remove-member" onClick={()=>{if(window.confirm(`Remove ${member.email} from this project?`))removeMember.mutate(member.id);}}>Remove</button>}</article>)}</div>
      {canManageMembers && <form className="member-form" onSubmit={e=>{e.preventDefault();addMember.mutate();}}><h3>Add a member</h3><label>Email address<input required type="email" value={memberEmail} onChange={e=>setMemberEmail(e.target.value)} placeholder="registered-user@example.com" /></label>{isProjectOwner && <label>Project role<select value={memberRole} onChange={e=>setMemberRole(e.target.value)}><option value="MEMBER">Member</option><option value="PROJECT_MANAGER">Project manager</option></select></label>}<button className="primary-button compact" disabled={addMember.isPending}>{addMember.isPending ? "Adding…" : "Add member"}</button></form>}
      {!canManageMembers && <p className="detail-hint">You can view project members. Only project owners and managers can manage membership.</p>}
    </section></div>}

    {taskForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setTaskForm(false);}}><form className="modal-card" onSubmit={e=>{e.preventDefault();saveTask.mutate();}}><div className="modal-title"><h2>{editingTask ? "Edit task" : "Create task"}</h2><button type="button" onClick={()=>setTaskForm(false)}>×</button></div>
      {!editingTask && <label>Project<select required value={taskProject} onChange={e=>setTaskProject(e.target.value)}>{projects.filter(p=>!p.is_archived).map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label>}
      <label>Title<input required maxLength={240} value={taskTitle} onChange={e=>setTaskTitle(e.target.value)} /></label><label>Description<textarea rows="3" value={taskDescription} onChange={e=>setTaskDescription(e.target.value)} /></label>
      <div className="two-fields"><label>Status<select value={taskStatus} onChange={e=>setTaskStatus(e.target.value)}>{STATUSES.map(s=><option key={s} value={s}>{s.replaceAll("_"," ")}</option>)}</select></label><label>Priority<select value={taskPriority} onChange={e=>setTaskPriority(e.target.value)}>{PRIORITIES.map(p=><option key={p}>{p}</option>)}</select></label></div>
      <div className="two-fields"><label>Assignee user ID<input type="number" min="1" placeholder="Optional" value={taskAssignee} onChange={e=>setTaskAssignee(e.target.value)} /></label><label>Due date<input type="datetime-local" value={taskDue} onChange={e=>setTaskDue(e.target.value)} /></label></div>
      <div className="form-actions"><button className="primary-button compact" disabled={saveTask.isPending}>{saveTask.isPending ? "Saving…" : "Save task"}</button><button type="button" onClick={()=>setTaskForm(false)}>Cancel</button></div>
    </form></div>}

    {activeTask && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setActiveTask(null);}}><section className="modal-card detail-card"><div className="modal-title"><h2>{activeTask.title}</h2><button onClick={()=>setActiveTask(null)}>×</button></div><p className="detail-project">{projectNameById[activeTask.project_id]} · {activeTask.status.replaceAll("_"," ")} · {activeTask.priority}</p><p>{activeTask.description || "No description provided."}</p><div className="form-actions"><button className="primary-button compact" onClick={()=>{openEditTask(activeTask);setActiveTask(null);}}>Edit task</button><button className="danger-button" onClick={()=>{if(window.confirm("Delete this task?"))deleteTask.mutate(activeTask);}}>Delete task</button></div>
      <hr/><h3>Comments</h3>{commentsQuery.data?.map(c=><article className="comment-item" key={c.id}>{editingCommentId === c.id ? <form className="comment-edit-form" onSubmit={e=>{e.preventDefault();updateComment.mutate({commentId:c.id,body:editingCommentBody.trim()});}}><textarea required rows="2" value={editingCommentBody} onChange={e=>setEditingCommentBody(e.target.value)} /><button className="primary-button compact" disabled={updateComment.isPending}>Save comment</button><button type="button" onClick={()=>setEditingCommentId(null)}>Cancel</button></form> : <><p>{c.body}</p><small>User #{c.author_id} · {new Date(c.created_at).toLocaleString()}</small>{c.author_id === user?.id && <div className="comment-actions"><button className="text-button" onClick={()=>{setEditingCommentId(c.id);setEditingCommentBody(c.body);}}>Edit</button><button className="remove-member" onClick={()=>{if(window.confirm("Delete this comment?"))deleteComment.mutate(c.id);}}>Delete</button></div>}</>}</article>)}{commentsQuery.isLoading && <small>Loading comments…</small>}<form className="comment-form" onSubmit={e=>{e.preventDefault();addComment.mutate();}}><textarea required rows="2" placeholder="Write a comment…" value={commentBody} onChange={e=>setCommentBody(e.target.value)} /><button className="primary-button compact" disabled={addComment.isPending}>Add comment</button></form>
      <hr/><h3>Project labels</h3><div className="project-label-management">{labelsQuery.data?.map(label=>{const attached=(taskLabelsQuery.data || []).some(item=>item.id===label.id);return <div className="project-label-row" key={label.id}><span className="label-chip" style={{borderColor:label.color}}>{label.name}</span>{attached ? <button className="text-button" onClick={()=>detachLabel.mutate(label.id)}>Detach</button> : <button className="text-button" onClick={()=>attachLabel.mutate(label.id)}>Attach</button>}{canManageTaskProject && <><button className="text-button" onClick={()=>{setEditingLabelId(label.id);setEditingLabelName(label.name);setEditingLabelColor(label.color);}}>Edit</button><button className="remove-member" onClick={()=>{if(window.confirm(`Delete label ${label.name}?`))deleteLabel.mutate(label.id);}}>Delete</button></>}{editingLabelId === label.id && <form className="label-edit-form" onSubmit={e=>{e.preventDefault();updateLabel.mutate({labelId:label.id,name:editingLabelName.trim(),color:editingLabelColor});}}><input aria-label="Edit label name" required value={editingLabelName} onChange={e=>setEditingLabelName(e.target.value)} /><input aria-label="Edit label color" type="color" value={editingLabelColor} onChange={e=>setEditingLabelColor(e.target.value)} /><button className="primary-button compact" disabled={updateLabel.isPending}>Save label</button><button type="button" onClick={()=>setEditingLabelId(null)}>Cancel</button></form>}</div>;})}{!labelsQuery.isLoading && !labelsQuery.data?.length && <small>No project labels created.</small>}</div><form className="label-form" onSubmit={e=>{e.preventDefault();addLabel.mutate();}}><input required placeholder="New label name" value={labelName} onChange={e=>setLabelName(e.target.value)} /><input aria-label="Label color" type="color" value={labelColor} onChange={e=>setLabelColor(e.target.value)} /><button className="primary-button compact" disabled={addLabel.isPending}>Create label</button></form>
    </section></div>}
  </main>;
}
