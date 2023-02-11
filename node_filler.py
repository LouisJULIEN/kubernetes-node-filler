from typing import Optional, List, TypedDict

from kubernetes.client import ApiClient

from constants import LABEL_NAME_FIRST_OF_NEW_NODE
from pod_number import compute_number_of_pod_to_allocate
from type_spec import NodeFillerSpec, PodV1PodTemplate


def register_node_filler(kubernetes_namespace: str, spec: NodeFillerSpec):
    pass


def check_nodes_status():
    pass


class RegisteredResources(TypedDict):
    nodes: List[str]
    created_pods_number: int
    non_attributed_pods_number: int


def fill_new_nodes(kubernetes_api_client: ApiClient(), kubernetes_namespace: str, config: NodeFillerSpec
                   ) -> RegisteredResources:
    registered_resources = {
        'nodes': [],
        'created_pods_number': 0,
        'non_attributed_pods_number': 0,
    }

    first_pods_of_node = kubernetes_api_client.list_namespaced_pod(
        kubernetes_namespace, {'label_selector': {LABEL_NAME_FIRST_OF_NEW_NODE: 'true'}})

    for a_first_pod in first_pods_of_node:
        a_node_to_fill_name = a_first_pod.spec.nodeName

        if a_node_to_fill_name is None:
            registered_resources['non_attributed_pods_number'] += 1
        else:
            # a node has actually been attributed to a_first_pod

            kubernetes_api_client.patch_namespaced_pod(
                kubernetes_namespace, a_first_pod.metadata.name,
                {
                    'metadata': {'labels': {LABEL_NAME_FIRST_OF_NEW_NODE: 'false'}},
                    'spec': {
                        # Make sure pod doesn't change node
                        'nodeName': a_node_to_fill_name,
                        # Reset antiAffinity
                        'affinity': {'podAntiAffinity': {'requiredDuringSchedulingIgnoredDuringExecution': None}}
                    },
                })

            registered_resources['nodes'].append(a_node_to_fill_name)
            node_spec = kubernetes_api_client.read_node(a_node_to_fill_name)

            max_allocatable_number_of_pod = compute_number_of_pod_to_allocate(
                node_spec,
                config['nodes']['resourceReservedPerNode'],
                config['podTemplate'])

            pod_spec = render_pod_spec(a_node_to_fill_name, config['podTemplate'])
            for _ in range(max_allocatable_number_of_pod):
                registered_resources['created_pods_number'] += 1
                kubernetes_api_client.create_namespaced_pod(kubernetes_namespace, pod_spec)

    return registered_resources


def render_pod_spec(node_name: Optional[str], pod_template: PodV1PodTemplate) -> PodV1PodTemplate:
    pod_template_copy = pod_template.copy()

    if node_name is not None:
        pod_template_copy['spec']['nodeName'] = node_name
        pod_template_copy['metadata']['labels'][LABEL_NAME_FIRST_OF_NEW_NODE] = 'false'
    else:
        pod_template_copy['metadata']['labels'][LABEL_NAME_FIRST_OF_NEW_NODE] = 'true'
        pod_template_copy['affinity']['podAntiAffinity']['requiredDuringSchedulingIgnoredDuringExecution'] = [{
            'podAffinityTerm': {
                'labelSelector': {
                    'matchExpressions': [{
                        'key': LABEL_NAME_FIRST_OF_NEW_NODE,
                        'operator': 'In',
                        'values': ['true']
                    }]
                }}
        }]
    return pod_template_copy
