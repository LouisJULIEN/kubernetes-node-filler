import uuid
from typing import Optional, TypedDict, List

from kubernetes import client as kubernetes_client

from constants import LABEL_NAME_FIRST_OF_NEW_NODE, ANNOTATION_NAME_MANAGED_BY, LABEL_NAME_REPEL_FIRST_POD_OF_NODE, \
    NO_NODE_ASSIGNED_LABEL
from logger import node_filler_logger
from pod_number_computation import compute_number_of_pod_to_allocate_on_node, determine_supernumerary_nodes
from type_spec import NodeFillerManifest, PodV1PodTemplate, RegisteredNodeFiller, NodeFillerStatus


class CreatedResources(TypedDict):
    new_created_pods_number: int


def find_and_fill_created_nodes(kubernetes_api_client: kubernetes_client,
                                node_filler_manifest: NodeFillerManifest) -> CreatedResources:
    new_created_pods_number = 0
    node_filler_namespace = node_filler_manifest['namespace']

    first_pods_of_node = kubernetes_api_client.CoreV1Api().list_namespaced_pod(
        node_filler_namespace, label_selector=f"{LABEL_NAME_FIRST_OF_NEW_NODE}=true")

    first_pods_of_node_list = first_pods_of_node.items
    node_filler_logger.debug(f'Found {len(first_pods_of_node_list)} new first pod(s)')

    for a_first_pod in first_pods_of_node_list:
        a_node_to_fill_name = a_first_pod.spec.node_name

        if a_node_to_fill_name is not None:
            # a node has actually been attributed to a_first_pod

            kubernetes_api_client.CoreV1Api().patch_namespaced_pod(
                a_first_pod.metadata.name,
                node_filler_namespace,
                {
                    'metadata': {'labels': {LABEL_NAME_FIRST_OF_NEW_NODE: 'false'}},
                    'spec': {
                        # Make sure pod doesn't change node
                        'nodeName': a_node_to_fill_name,
                    },
                })

            node_spec = kubernetes_api_client.CoreV1Api().read_node(a_node_to_fill_name)

            max_allocatable_number_of_pod_on_node = compute_number_of_pod_to_allocate_on_node(
                node_spec,
                node_filler_manifest['spec']['nodes']['resourceReservedPerNode'],
                node_filler_manifest['spec']['podTemplate'])
            max_allocatable_number_of_pod_on_node -= 1  # remove the first pod which is already running on the node

            node_filler_logger.debug(
                f'Filling node {a_node_to_fill_name} with {max_allocatable_number_of_pod_on_node} new pods')
            pod_spec = render_pod_spec(node_filler_manifest['name'],
                                       node_filler_manifest['spec']['podTemplate'],
                                       a_node_to_fill_name)

            for _ in range(max_allocatable_number_of_pod_on_node):
                new_created_pods_number += 1
                kubernetes_api_client.CoreV1Api().create_namespaced_pod(node_filler_namespace, pod_spec)

    return {'new_created_pods_number': new_created_pods_number}


def empty_supernumerary_nodes(kubernetes_api_client: kubernetes_client, node_filler: RegisteredNodeFiller) -> List[str]:
    nodes_to_empty = determine_supernumerary_nodes(node_filler['status'])
    for a_node_to_empty in nodes_to_empty:
        empty_node(kubernetes_api_client, node_filler['manifest'], a_node_to_empty)

    return nodes_to_empty


def empty_node(kubernetes_api_client: kubernetes_client, node_filler: NodeFillerManifest, node_name: str):
    node_filler_logger.info(f'Emptying node {node_name}')
    node_filler_namespace = node_filler['namespace']

    pods_on_node = kubernetes_api_client.CoreV1Api().list_namespaced_pod(
        node_filler_namespace,
        label_selector=f'{LABEL_NAME_FIRST_OF_NEW_NODE}=true',
        field_selector=f'spec.nodeName={node_name}'
    )

    for a_pod_on_node in pods_on_node.items:
        pod_name = a_pod_on_node.metadata.name
        kubernetes_api_client.CoreV1Api().delete_namespaced_pod(pod_name, node_filler_namespace)
        node_filler_logger.debug(f'Deleted pod {pod_name} in node {node_name}')

    node_filler_logger.info(f'Node {node_name} emptied')


def create_new_first_pods(kubernetes_api_client: kubernetes_client,
                          number_of_new_pods: int,
                          node_filler_manifest: NodeFillerManifest) -> CreatedResources:
    node_filler_logger.debug(f'Creating {number_of_new_pods} new first pod(s)')

    new_created_pods_number = 0
    node_filler_namespace = node_filler_manifest['namespace']

    for _ in range(number_of_new_pods):
        pod_spec = render_pod_spec(node_filler_manifest['name'], node_filler_manifest['spec']['podTemplate'], None)
        kubernetes_api_client.CoreV1Api().create_namespaced_pod(node_filler_namespace, pod_spec)
        new_created_pods_number += 1

    return {'new_created_pods_number': new_created_pods_number}


def render_pod_spec(node_filler_name: str,
                    pod_template: PodV1PodTemplate,
                    node_name: Optional[str]) -> PodV1PodTemplate:
    pod_template_copy = pod_template['template'].copy()
    pod_template_copy['metadata']['name'] = node_filler_name + '-' + str(uuid.uuid4())[:6]
    pod_template_copy['metadata']['labels'][ANNOTATION_NAME_MANAGED_BY] = node_filler_name

    if node_name is not None:
        pod_template_copy['spec']['nodeName'] = node_name
        pod_template_copy['metadata']['labels'][LABEL_NAME_FIRST_OF_NEW_NODE] = 'false'
        pod_template_copy['metadata']['labels'][LABEL_NAME_REPEL_FIRST_POD_OF_NODE] = 'false'
    else:
        pod_template_copy['metadata']['labels'][LABEL_NAME_FIRST_OF_NEW_NODE] = 'true'
        pod_template_copy['metadata']['labels'][LABEL_NAME_REPEL_FIRST_POD_OF_NODE] = 'true'

        pod_template_copy['affinity'] = {'podAntiAffinity': {'requiredDuringSchedulingIgnoredDuringExecution': {
            'labelSelector': {
                'matchExpressions': [{
                    'key': LABEL_NAME_REPEL_FIRST_POD_OF_NODE,
                    'operator': 'In',
                    'values': ['true']
                }]
            }
        }}}
    return pod_template_copy
