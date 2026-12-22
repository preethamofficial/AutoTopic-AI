const $ = (selector) => document.querySelector(selector);
const notice = $('#notice');
let projects = [];
function message(text, error = false) { notice.textContent = text; notice.classList.toggle('error', error); }
function element(tag, text, className) { const node = document.createElement(tag); if (text !== undefined) node.textContent = text; if (className) node.className = className; return node; }
async function request(path, options = {}) {
  const response = await fetch(path, { ...options, headers: { 'Content-Type': 'application/json', ...(options.headers || {}) } });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Please check the entered information.');
  return data;
}
async function post(path, data = {}) { return request(path, { method: 'POST', body: JSON.stringify(data) }); }
function renderProjects(items) {
  const list = $('#projects'); const select = $('#project-select'); const previous = select.value;
  list.replaceChildren(); select.replaceChildren(new Option('Select a project', ''));
  if (!items.length) list.append(element('p', 'No projects yet. Create your first project to begin.', 'empty'));
  for (const project of items) {
    const item = element('article', undefined, 'item'); const info = element('div');
    info.append(element('strong', project.spec.objective), element('p', project.spec.intended_use));
    item.append(info, element('span', project.state, 'badge')); list.append(item);
    select.add(new Option(project.spec.objective, project.id));
  }
  if (items.some((item) => item.id === previous)) select.value = previous;
}
function renderJobs(items) {
  const list = $('#jobs'); list.replaceChildren();
  if (!items.length) list.append(element('p', 'No inspections yet. Create one when your images are ready.', 'empty'));
  for (const job of items) {
    const item = element('article', undefined, 'item'); const info = element('div');
    const project = projects.find((p) => p.id === job.project_id);
    info.append(element('strong', project ? project.spec.objective : 'Project'), element('p', `Attempt ${job.attempts} of ${job.max_attempts}`));
    if (job.error) info.append(element('p', job.error));
    const actions = element('div', undefined, 'item-actions');
    actions.append(element('span', job.status, `badge ${job.status.toLowerCase()}`));
    if (job.status === 'QUEUED' || job.status === 'RUNNING') {
      if (job.status === 'QUEUED') {
        const run = element('button', 'Run', 'quiet'); run.type = 'button';
        run.addEventListener('click', async () => { run.disabled = true; message('Inspecting your dataset. This may take a moment.'); try { const result = await post(`/api/jobs/${job.id}/run`); message(result.status === 'SUCCEEDED' ? 'Inspection completed. Open the results to review issues.' : `Inspection ${result.status.toLowerCase()}. ${result.error || ''}`, result.status !== 'SUCCEEDED'); await refresh(false); } catch (error) { message(error.message, true); run.disabled = false; } });
        actions.append(run);
      }
      const cancel = element('button', 'Cancel', 'quiet'); cancel.type = 'button';
      cancel.addEventListener('click', async () => { try { await post(`/api/jobs/${job.id}/cancel`); message('Inspection cancelled. An active read may finish in the background.'); await refresh(false); } catch (error) { message(error.message, true); } }); actions.append(cancel);
    }
    if (job.status === 'SUCCEEDED') {
      const view = element('button', 'Results', 'quiet'); view.type = 'button';
      view.addEventListener('click', async () => { try { const data = await request(`/api/jobs/${job.id}`); const result = data.result; const summary = `${result.usable_images} usable images · ${result.issues.length} issue(s) · ${Object.entries(result.classes).map(([key,value]) => `${key}: ${value}`).join(', ')}`; info.append(element('p', summary)); for (const issue of result.issues.slice(0, 30)) info.append(element('p', `${issue.path}: ${issue.reason}`)); if (result.issues.length > 30) info.append(element('p', `Showing 30 of ${result.issues.length} issues. Use the CLI for the complete report.`)); view.disabled = true; } catch (error) { message(error.message, true); } }); actions.append(view);
    }
    item.append(info, actions); list.append(item);
  }
}
function renderIncidents(items) {
  const list = $('#incidents'); list.replaceChildren();
  if (!items.length) list.append(element('p', 'No open incidents recorded. Run a check for the latest status.', 'empty'));
  for (const incident of items) {
    const item = element('article', undefined, 'item'); const info = element('div');
    info.append(element('strong', incident.code === 'JOB_FAILED' ? 'Inspection failed' : 'Inspection may have stopped'), element('p', incident.detail));
    const actions = element('div', undefined, 'item-actions');
    actions.append(element('span', 'OPEN', 'badge failed'));
    if (incident.code === 'LEASE_EXPIRED') {
      const retry = element('button', 'Retry inspection', 'quiet'); retry.type = 'button';
      retry.addEventListener('click', async () => { retry.disabled = true; message('Retrying the read-only inspection.'); try { const result = await post(`/api/incidents/${incident.id}/recover`); message(result.status === 'SUCCEEDED' ? 'Inspection recovered.' : 'Inspection was not recovered.', result.status !== 'SUCCEEDED'); await refresh(false); } catch (error) { message(error.message, true); retry.disabled = false; } });
      actions.append(retry);
    }
    item.append(info, actions); list.append(item);
  }
}
async function refresh(showMessage = true) {
  try { const data = await request('/api/overview'); projects = data.projects; $('#projects-count').textContent = data.totals.projects; $('#jobs-count').textContent = data.totals.jobs; $('#complete-count').textContent = data.totals.complete; renderProjects(data.projects); renderJobs(data.jobs); renderIncidents(data.incidents); if (showMessage) message('Workspace is ready. All activity stays local.'); }
  catch (error) { message(`Could not load workspace: ${error.message}`, true); }
}
$('#refresh').addEventListener('click', () => refresh());
$('#scan').addEventListener('click', async () => { try { const result = await post('/api/incidents/scan'); message(`Check complete. ${result.open} open incident(s).`); await refresh(false); } catch (error) { message(error.message, true); } });
$('#project-form').addEventListener('submit', async (event) => { event.preventDefault(); const button = event.target.querySelector('button'); button.disabled = true; try { const data = new FormData(event.target); await post('/api/projects', { objective: data.get('objective'), intended_use: data.get('intended_use') }); event.target.reset(); message('Project created. You can now create an inspection.'); await refresh(false); } catch (error) { message(error.message, true); } finally { button.disabled = false; } });
$('#job-form').addEventListener('submit', async (event) => { event.preventDefault(); const button = event.target.querySelector('button'); button.disabled = true; try { const data = new FormData(event.target); await post('/api/jobs', { project_id: data.get('project_id'), dataset: data.get('dataset') }); message('Inspection created. Select Run to start it.'); await refresh(false); } catch (error) { message(error.message, true); } finally { button.disabled = false; } });
refresh();
