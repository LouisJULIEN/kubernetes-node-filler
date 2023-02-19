import uuid
from typing import Optional, TypedDict, List

from kubernetes import client as kubernetes_client

from constants import LABEL_NAME_FIRST_OF_NEW_NODE, ANNOTATION_NAME_MANAGED_BY, LABEL_NAME_REPEL_FIRST_OF_NEW_NODE
from logger import node_filler_logger
from pod_number_computation import compute_number_of_pod_to_allocate_on_node
from type_spec import NodeFillerManifest, PodV1PodTemplate


class RegisteredResources(TypedDict):
    newly_managed_nodes: List[str]  # new nodes found
    created_pods_number: int  # number of created pod.
    non_attributed_first_pods_number: int  # number of pod that are still not attribuated to a node


def find_and_fill_created_nodes(kubernetes_api_client: kubernetes_client,
                                node_filler_manifest: NodeFillerManifest) -> RegisteredResources:
    registered_resources = {
        'newly_managed_nodes': [],
        'created_pods_number': 0,
        'non_attributed_first_pods_number': 0,
    }
    kubernetes_namespace = node_filler_manifest['namespace']

    first_pods_of_node = kubernetes_api_client.CoreV1Api().list_namespaced_pod(
        kubernetes_namespace, label_selector=f"{LABEL_NAME_FIRST_OF_NEW_NODE}=true")

    first_pods_of_node_list = first_pods_of_node.items
    node_filler_logger.debug(f'Found {len(first_pods_of_node_list)} new first pod(s)')

    for a_first_pod in first_pods_of_node_list:
        a_node_to_fill_name = a_first_pod.spec.node_name

        if a_node_to_fill_name is None:
            registered_resources['non_attributed_first_pods_number'] += 1
        else:
            # a node has actually been attributed to a_first_pod

            kubernetes_api_client.CoreV1Api().patch_namespaced_pod(
                a_first_pod.metadata.name,
                kubernetes_namespace,
                {
                    'metadata': {'labels': {LABEL_NAME_FIRST_OF_NEW_NODE: 'false'}},
                    'spec': {
                        # Make sure pod doesn't change node
                        'nodeName': a_node_to_fill_name,
                    },
                })

            registered_resources['newly_managed_nodes'].append(a_node_to_fill_name)
            node_spec = kubernetes_api_client.CoreV1Api().read_node(a_node_to_fill_name)

            max_allocatable_number_of_pod_on_node = compute_number_of_pod_to_allocate_on_node(
                node_spec,
                node_filler_manifest['spec']['nodes']['resourceReservedPerNode'],
                node_filler_manifest['spec']['podTemplate'])
            max_allocatable_number_of_pod_on_node -= 1  # remove the first pod which is already running on the node

            node_filler_logger.debug(
                f'Filling node {a_node_to_fill_name} with {max_allocatable_number_of_pod_on_node} new pods')

            for _ in range(max_allocatable_number_of_pod_on_node):
                pod_spec = render_pod_spec(a_node_to_fill_name,
                                           node_filler_manifest['spec']['podTemplate'],
                                           node_filler_manifest['name'])
                registered_resources['created_pods_number'] += 1
                kubernetes_api_client.CoreV1Api().create_namespaced_pod(kubernetes_namespace, pod_spec)

    return registered_resources


def remove_supernumerary_nodes(kubernetes_api_client: kubernetes_client):
    node_filler_logger.warn('not implemented yet')
    pass


def create_new_first_pods(kubernetes_api_client: kubernetes_client,
                          number_of_new_pods: int,
                          node_filler_manifest: NodeFillerManifest) -> RegisteredResources:
    node_filler_logger.debug(f'Creating {number_of_new_pods} new first pod(s)')

    kubernetes_namespace = node_filler_manifest['namespace']
    registered_resources = {
        'newly_managed_nodes': [],
        'created_pods_number': 0,
        'non_attributed_first_pods_number': 0,
    }

    for _ in range(number_of_new_pods):
        pod_spec = render_pod_spec(None, node_filler_manifest['spec']['podTemplate'], node_filler_manifest['name'])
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
        pod_template_copy['metadata']['labels'][LABEL_NAME_REPEL_FIRST_OF_NEW_NODE] = 'false'
    else:
        pod_template_copy['metadata']['labels'][LABEL_NAME_FIRST_OF_NEW_NODE] = 'true'
        pod_template_copy['metadata']['labels'][LABEL_NAME_REPEL_FIRST_OF_NEW_NODE] = 'true'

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
                        'key': LABEL_NAME_REPEL_FIRST_OF_NEW_NODE,
                        'operator': 'In',
                        'values': ['true']
                    }]
                }}
        }]
    return pod_template_copy
