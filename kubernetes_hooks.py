from constants import LABEL_NAME_REPEL_FIRST_POD_OF_NODE
from logger import node_filler_logger
from node_filler import all_node_fillers
from pod_number_computation import _resource_requested_by_pod, ComputeResource
from type_spec import NodeFillerManifest


def register_new_node_filler(raw_manifest: NodeFillerManifest):
    manifest = check_node_filler_manifest(raw_manifest)

    node_filler_uid = manifest['uid']
    node_filler_logger.info(f'Registered need node filler with name "{manifest["name"]}" '
                            f'and uid "{node_filler_uid}"')

    all_node_fillers[node_filler_uid] = {
        'manifest': manifest,
        'status': {
            'metric_value': None,
            'minimum_pod_number_wanted_value': None,
            'metric_last_evaluated_at': None,

            'currently_created_pod_number': 0,
            'first_pods_of_node_number': 0,
            'managed_nodes': [],
        }
    }


def check_node_filler_manifest(manifest) -> NodeFillerManifest:
    # TODO: check metric exists

    assert 'affinity' not in manifest['spec']['podTemplate']['template']['spec'].keys(), \
        "Can't have 'affinity' in spec.podTemplate.template.spec"
    manifest['spec']['podTemplate']['template']['spec']['affinity'] = {
        'podAntiAffinity': {'requiredDuringSchedulingIgnoredDuringExecution': [{
            'podAffinityTerm': {
                'labelSelector': {
                    'matchExpressions': [{
                        'key': LABEL_NAME_REPEL_FIRST_POD_OF_NODE,
                        'operator': 'In',
                        'values': ['true']
                    }]
                }}
        }]}
    }

    # TODO: create one podTemplate in k8s to check spec

    total_cpu_request = _resource_requested_by_pod(manifest['spec']['podTemplate']['template']['spec'],
                                                   ComputeResource.CPU)
    total_memory_request = _resource_requested_by_pod(manifest['spec']['podTemplate']['template']['spec'],
                                                      ComputeResource.MEMORY)

    assert total_cpu_request != 0.0, '"spec.podTemplate" must have at least one non zero resources.requests.cpu'
    assert total_memory_request != 0.0, '"spec.podTemplate" must have at least one non zero resources.requests.memory'

    return manifest


def unregister_node_filter(node_filler_uid: str) -> bool:
    uid_is_in_registered_node_filler = node_filler_uid in all_node_fillers.keys()

    if uid_is_in_registered_node_filler:
        del all_node_fillers[node_filler_uid]

    return uid_is_in_registered_node_filler
