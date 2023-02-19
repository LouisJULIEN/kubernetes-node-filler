from node_filler import all_node_fillers
from type_spec import NodeFillerManifest


def register_new_node_filler(manifest: NodeFillerManifest):
    node_filler_uid = manifest['uid']
    if node_filler_uid not in all_node_fillers.keys():
        all_node_fillers[node_filler_uid] = {
            'manifest': manifest,
            'status': {
                'metric_value': None,
                'minimum_pod_number_wanted_value': None,
                'metric_last_evaluated_at': None,
                'currently_running_pod_number': None,
            }
        }
    else:
        all_node_fillers[node_filler_uid]['manifest'] = manifest


def unregister_node_filter(node_filler_uid: str) -> bool:
    uid_is_in_registered_node_filler = node_filler_uid in all_node_fillers.keys()

    if uid_is_in_registered_node_filler:
        del all_node_fillers[node_filler_uid]

    return uid_is_in_registered_node_filler


def check_nodes_status():
    pass
