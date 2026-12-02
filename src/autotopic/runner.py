"""Run a single local inspection with persisted state and explicit failure reporting."""
from .configuration import ConfigStore
from .control import Store, authorize_provider
from .pipeline import inspect_dataset


def run_inspection(database, project_id, dataset):
    store = Store(database)
    authorize_provider(ConfigStore(database).get(), 'local')
    project = store.get(project_id)
    if project['state'] != 'READY':
        raise ValueError('project must be READY')
    running = store.transition(project_id, 'RUNNING', project['revision'])
    try:
        result = inspect_dataset(dataset)[1]
    except Exception:
        current = store.get(project_id)
        if current['state'] == 'RUNNING' and current['revision'] == running['revision']:
            store.transition(project_id, 'FAILED', current['revision'])
        raise
    current = store.get(project_id)
    if current['state'] != 'RUNNING' or current['revision'] != running['revision']:
        raise ValueError('project state changed during inspection; result not accepted')
    store.transition(project_id, 'SUCCEEDED', current['revision'])
    return result
