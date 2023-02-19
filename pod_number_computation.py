import enum

from type_spec import PodV1PodTemplate, ResourceReservedSpec


class ComputeResource(enum.Enum):
    CPU = 'cpu'
    MEMORY = 'memory'


def compute_number_of_pod_to_allocate_on_node(kubernetes_node,
                                              reserved_resource: ResourceReservedSpec,
                                              pod_template: PodV1PodTemplate) -> int:
    kubernetes_node_cpu = kubernetes_node['status']['allocatable']['cpu']
    kubernetes_node_memory = kubernetes_node['status']['allocatable']['memory']

    cpu_available_for_use = kubernetes_node_cpu - reserved_resource['cpu']
    memory_available_for_use = kubernetes_node_memory - reserved_resource['memory']

    cpu_used_per_pod = _resource_requested_by_pod(pod_template['template']['spec'], ComputeResource.CPU)
    memory_used_per_pod = _resource_requested_by_pod(pod_template['template']['spec'], ComputeResource.MEMORY)

    max_pod_by_cpu = cpu_available_for_use // cpu_used_per_pod
    max_pod_by_memory = memory_available_for_use // memory_used_per_pod

    return min(max_pod_by_cpu, max_pod_by_memory)


def _resource_requested_by_pod(pod_spec, resource_type: ComputeResource) -> float:
    total_resources_requested = 0.0

    for a_container in pod_spec.init_containers + pod_spec.containers:
        resource_requested = a_container.resources.requests[resource_type]
        resource_requested_float = _convert_resource_to_float(resource_requested)

        total_resources_requested += resource_requested_float

    return total_resources_requested


def _convert_resource_to_float(resource_requested: str) -> float:
    last_character = resource_requested[-1]
    if last_character.isalpha():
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
