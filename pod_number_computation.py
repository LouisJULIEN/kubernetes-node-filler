from math import floor
from typing import List

from constants import ComputeResource
from logger import node_filler_logger
from type_spec import PodV1PodTemplate, ResourceReservedSpec, NodeFillerStatus


def compute_number_of_pod_to_allocate_on_node(kubernetes_node,
                                              reserved_resource: ResourceReservedSpec,
                                              pod_template: PodV1PodTemplate) -> int:
    kubernetes_node_name = kubernetes_node.metadata.name
    kubernetes_node_cpu = kubernetes_node.status.allocatable['cpu']
    kubernetes_node_memory = kubernetes_node.status.allocatable['memory']
    kubernetes_node_max_pod = int(kubernetes_node.status.allocatable['pods'])

    cpu_available_for_use = _convert_resource_to_float(kubernetes_node_cpu) - \
                            _convert_resource_to_float(reserved_resource['cpu'])
    memory_available_for_use = _convert_resource_to_float(kubernetes_node_memory) - \
                               _convert_resource_to_float(reserved_resource['memory'])
    number_of_pod_available_for_use = kubernetes_node_max_pod - reserved_resource['pods']

    cpu_used_per_pod = _resource_requested_by_pod(pod_template['template']['spec'], ComputeResource.CPU)
    memory_used_per_pod = _resource_requested_by_pod(pod_template['template']['spec'], ComputeResource.MEMORY)

    max_number_of_pod_by_cpu = cpu_available_for_use // cpu_used_per_pod
    max_number_of_pod_by_memory = memory_available_for_use // memory_used_per_pod

    max_number_of_pod_overall = floor(min(max_number_of_pod_by_cpu, max_number_of_pod_by_memory))
    max_pod_on_node = min(max_number_of_pod_overall, number_of_pod_available_for_use)
    if max_pod_on_node != max_number_of_pod_overall:
        node_filler_logger.debug(f'Max number of pods allocatable is limiting factor on node {kubernetes_node_name}')

    return max_pod_on_node


def _resource_requested_by_pod(pod_spec, resource_type: ComputeResource) -> float:
    total_resources_requested = 0.0
    resource_type_label = resource_type.value

    for a_container in pod_spec.get('init_containers', []) + pod_spec.get('containers', []):
        resource_requested = a_container.get('resources', {}).get('requests', {}).get(resource_type_label, '0')
        resource_requested_float = _convert_resource_to_float(resource_requested)

        total_resources_requested += resource_requested_float

    return total_resources_requested


def _convert_resource_to_float(resource_requested: str) -> float:
    last_two_characters = resource_requested[-2:].lower() if len(resource_requested) >= 2 else ''
    last_character = resource_requested[-1]

    if last_two_characters.isalpha():
        if last_two_characters == 'ki':
            return float(resource_requested[:-2]) * 1e3
        if last_two_characters == 'mi':
            return float(resource_requested[:-2]) * 1e6
        if last_two_characters == 'gi':
            return float(resource_requested[:-2]) * 1e9
    elif last_character.isalpha():
        if last_character == 'n':
            return float(resource_requested[:-1]) * 1e-6
        elif last_character == 'm':
            return float(resource_requested[:-1]) * 1e-3
        elif last_character == 'k':
            return float(resource_requested[:-1]) * 1e3
        elif last_character == 'M':
            return float(resource_requested[:-1]) * 1e6
        elif last_character == 'G':
            return float(resource_requested[:-1]) * 1e9
        elif last_character == 'T':
            return float(resource_requested[:-1]) * 1e12
        raise f'Unknown last character "${last_character}" for spec ${resource_requested}'
    else:
        return float(resource_requested)


def determine_supernumerary_nodes(node_filler_status: NodeFillerStatus) -> List[str]:
    """
    implementation is O(2^number_of_nodes) complex
    """
    managed_nodes = node_filler_status['managedNodes']
    minimum_number_of_pods = node_filler_status['minimumPodNumberWantedValue']
    total_pod_number = node_filler_status['currentlyCreatedPodNumber']

    def score_to_maximize(nodes_to_remove: List[str]) -> int:
        pod_number_after_nodes_removal = total_pod_number
        for a_node_to_remove in nodes_to_remove:
            pod_number_after_nodes_removal -= managed_nodes[a_node_to_remove]['total']

        if pod_number_after_nodes_removal < minimum_number_of_pods:
            return - 1_000_000_000
        elif pod_number_after_nodes_removal > minimum_number_of_pods:
            return minimum_number_of_pods - pod_number_after_nodes_removal
        else:
            # pod_number_after_nodes_removal == minimum_number_of_pods
            return len(nodes_to_remove)  # we want to maximize the number of nodes deleted

    node_names = sorted(list(managed_nodes.keys()))
    total_number_nodes = len(node_names)

    def rec_compute_best_score_by_node_removed(current_index, currently_removed_nodes: List[str]):
        if current_index >= total_number_nodes:
            return score_to_maximize(currently_removed_nodes), currently_removed_nodes

        score_without_current, removed_nodes_without_current = rec_compute_best_score_by_node_removed(
            current_index + 1, currently_removed_nodes + [node_names[current_index]])
        score_with_current, removed_nodes_with_current = rec_compute_best_score_by_node_removed(
            current_index + 1, currently_removed_nodes)

        if score_with_current >= score_without_current:
            return score_with_current, removed_nodes_with_current
        else:
            return score_without_current, removed_nodes_without_current

    _, best_nodes_to_remove = rec_compute_best_score_by_node_removed(0, [])
    return best_nodes_to_remove
