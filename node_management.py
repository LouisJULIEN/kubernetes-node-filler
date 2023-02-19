import uuid
from typing import Optional, TypedDict, List

from kubernetes import client as kubernetes_client

from constants import LABEL_NAME_FIRST_OF_NEW_NODE, ANNOTATION_NAME_MANAGED_BY
from pod_number_computation import compute_number_of_pod_to_allocate_on_node
from type_spec import NodeFillerManifest, PodV1PodTemplate


class RegisteredResources(TypedDict):
    nodes: List[str]  # new node found
    created_pods_number: int  # number of created pod.
    non_attributed_first_pods_number: int  # number of pod that are still not attribuated to a node


def find_and_fill_created_nodes(kubernetes_api_client: kubernetes_client, kubernetes_namespace: str,
                                node_filler_manifest: NodeFillerManifest) -> RegisteredResources:
    registered_resources = {
        'nodes': [],
        'created_pods_number': 0,
        'non_attributed_first_pods_number': 0,
    }

    first_pods_of_node = kubernetes_api_client.list_namespaced_pod(
        kubernetes_namespace, {'label_selector': {LABEL_NAME_FIRST_OF_NEW_NODE: 'true'}})

    for a_first_pod in first_pods_of_node:
        a_node_to_fill_name = a_first_pod.spec.nodeName

        if a_node_to_fill_name is None:
            registered_resources['non_attributed_first_pods_number'] += 1
        else:
            # a node has actually been attributed to a_first_pod

            kubernetes_api_client.patch_namespaced_pod(
                kubernetes_namespace, a_first_pod.metadata.name, {
                    # Make sure pod doesn't change node
                    'spec': {'nodeName': a_node_to_fill_name, },
                })

            registered_resources['nodes'].append(a_node_to_fill_name)
            node_spec = kubernetes_api_client.read_node(a_node_to_fill_name)

            max_allocatable_number_of_pod_on_node = compute_number_of_pod_to_allocate_on_node(
                node_spec,
                node_filler_manifest['spec']['nodes']['resourceReservedPerNode'],
                node_filler_manifest['spec']['podTemplate'])

            pod_spec = render_pod_spec(a_node_to_fill_name,
                                       node_filler_manifest['spec']['podTemplate'],
                                       node_filler_manifest['name'])
            for _ in range(max_allocatable_number_of_pod_on_node):
                registered_resources['created_pods_number'] += 1
                kubernetes_api_client.create_namespaced_pod(kubernetes_namespace, pod_spec)

    return registered_resources


def remove_supernumerary_nodes(kubernetes_api_client: kubernetes_client):
    print('not implemented yet')
    pass


def create_new_first_pods(kubernetes_api_client: kubernetes_client,
                          number_of_new_pods: int,
                          node_filler_manifest: NodeFillerManifest) -> RegisteredResources:
    kubernetes_namespace = node_filler_manifest['namespace']
    registered_resources = {
        'nodes': [],
        'created_pods_number': 0,
        'non_attributed_first_pods_number': 0,
    }
    pod_spec = render_pod_spec(None, node_filler_manifest['spec']['podTemplate'], node_filler_manifest['name'])
    for _ in range(number_of_new_pods):
        kubernetes_api_client.CoreV1Api().create_namespaced_pod(kubernetes_namespace, pod_spec)
        registered_resources['non_attributed_first_pods_number'] += 1
        registered_resources['created_pods_number'] += 1

    return registered_resources


def render_pod_spec(node_name: Optional[str], pod_template: PodV1PodTemplate,
                    node_filler_name: str) -> PodV1PodTemplate:
    pod_template_copy = pod_template['template'].copy()
    pod_template_copy['metadata']['name'] = node_filler_name + '-' + str(uuid.uuid4())[:6]
    pod_template_copy['metadata']['annotations'][ANNOTATION_NAME_MANAGED_BY] = node_filler_name

    if node_name is not None:
        pod_template_copy['spec']['nodeName'] = node_name
        pod_template_copy['metadata']['labels'][LABEL_NAME_FIRST_OF_NEW_NODE] = 'false'
    else:
        pod_template_copy['metadata']['labels'][LABEL_NAME_FIRST_OF_NEW_NODE] = 'true'

        # Yeah, that block of code could be better
        if 'affinity' not in pod_template_copy.keys():
            pod_template_copy['affinity'] = {}
        if 'podAntiAffinity' not in pod_template_copy['affinity'].keys():
            pod_template_copy['affinity']['podAntiAffinity'] = {}
        if 'requiredDuringSchedulingIgnoredDuringExecution' \
                not in pod_template_copy['affinity']['podAntiAffinity'].keys():
            pod_template_copy['affinity']['podAntiAffinity']['requiredDuringSchedulingIgnoredDuringExecution'] = {}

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
