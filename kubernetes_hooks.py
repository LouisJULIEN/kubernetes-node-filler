from logger import node_filler_logger
from node_filler import all_node_fillers
from type_spec import NodeFillerManifest


def register_new_node_filler(manifest: NodeFillerManifest):
    node_filler_logger.info(f'Registered need node filler with name "{manifest["name"]}" '
                            f'and uid "{manifest["uid"]}"')

    # TODO: create one podTemplate in k8s to check spec

    node_filler_uid = manifest['uid']

    has_at_least_one_cpu_request = False
    has_at_least_one_memory_request = False
    for a_container in manifest['spec']['podTemplate']['template']['spec'].get('init_containers', []) + \
                       manifest['spec']['podTemplate']['template']['spec'].get('containers', []):
        has_at_least_one_cpu_request = has_at_least_one_cpu_request or 'cpu' in a_container['resources'][
            'requests'].keys()
        has_at_least_one_memory_request = has_at_least_one_memory_request or 'memory' in a_container['resources'][
            'requests'].keys()

    assert has_at_least_one_cpu_request, '"spec.podTemplate" must have at least resources.requests.cpu set'
    assert has_at_least_one_memory_request, '"spec.podTemplate" must have at least resources.requests.memory set'

    if node_filler_uid not in all_node_fillers.keys():
        all_node_fillers[node_filler_uid] = {
            'manifest': manifest,
            'status': {
                'metric_value': None,
                'minimum_pod_number_wanted_value': None,
                'metric_last_evaluated_at': None,

                'currently_running_pod_number': 0,
                'non_attributed_first_pods_number': 0,
                'managed_nodes': [],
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
