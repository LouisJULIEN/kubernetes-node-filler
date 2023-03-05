from kubernetes import client as kubernetes_client

from constants import LABEL_NAME_FIRST_OF_NEW_NODE, ANNOTATION_NAME_MANAGED_BY
from logger import node_filler_logger
from metric import get_node_filler_metric_value
from node_management import create_new_first_pods, remove_supernumerary_nodes, find_and_fill_created_nodes
from type_spec import AllRegisteredNodeFiller, NodeFillerStatus, RegisteredNodeFiller

all_node_fillers: AllRegisteredNodeFiller = {}


def refresh_node_filler_status(kubernetes_api_client: kubernetes_client,
                               a_node_filler: RegisteredNodeFiller,
                               refresh_metric: bool):
    a_node_filler_manifest = a_node_filler['manifest']
    node_filler_namespace = a_node_filler_manifest['namespace']
    node_filler_name = a_node_filler_manifest['name']
    a_node_filler_status: NodeFillerStatus = a_node_filler['status']

    node_filler_logger.info(f'Refreshing status for {node_filler_name}')

    pods_managed_by_node_filler = kubernetes_api_client.CoreV1Api().list_namespaced_pod(
        node_filler_namespace, label_selector=f"{ANNOTATION_NAME_MANAGED_BY}={node_filler_name}").items

    a_node_filler_status['currentlyCreatedPodNumber'] = len(pods_managed_by_node_filler)
    a_node_filler_status['firstPodsOfNodeNumber'] = len(kubernetes_api_client.CoreV1Api().list_namespaced_pod(
        node_filler_namespace, label_selector=f"{LABEL_NAME_FIRST_OF_NEW_NODE}=true").items)

    node_managed_by_node_filler = {p.spec.node_name for p in pods_managed_by_node_filler}
    # node_managed_by_node_filler is a set to remove duplicates
    if None in node_managed_by_node_filler:
        node_managed_by_node_filler.remove(None)

    number_pod_per_node = {}
    for a_pod in pods_managed_by_node_filler:
        pod_node_name = a_pod.spec.node_name
        pod_phase = a_pod.status.phase

        if pod_node_name not in number_pod_per_node.keys():
            number_pod_per_node[pod_node_name] = {'total': 1}
        else:
            number_pod_per_node[pod_node_name]['total'] += 1

        if pod_phase not in number_pod_per_node[pod_node_name].keys():
            number_pod_per_node[pod_node_name][pod_phase] = 1
        else:
            number_pod_per_node[pod_node_name][pod_phase] += 1

    if None in number_pod_per_node.keys():
        number_pod_per_node['_no_node_assigned'] = number_pod_per_node.pop(None)

    a_node_filler_status['managedNodes'] = number_pod_per_node

    if refresh_metric:
        metric_evaluation = get_node_filler_metric_value(a_node_filler, kubernetes_api_client)
        a_node_filler_status = dict(a_node_filler_status, **metric_evaluation)

    a_node_filler['status'] = a_node_filler_status

    node_filler_logger.debug(a_node_filler['status'])

    # TODO: patch custom resource status in kubernetes


def adjust_pod_number_for_all_node_fillers(kubernetes_api_client: kubernetes_client):
    for a_node_filler in all_node_fillers.values():
        node_filler_logger.info(f'Looking at node filler {a_node_filler["manifest"]["name"]}'
                                f' in namespace {a_node_filler["manifest"]["namespace"]}')

        created_resources = find_and_fill_created_nodes(kubernetes_api_client, a_node_filler['manifest'])
        refresh_node_filler_status(kubernetes_api_client, a_node_filler, True)

        a_node_filler_status: NodeFillerStatus = a_node_filler['status']
        minimum_number_of_pod_to_run = a_node_filler_status['minimumPodNumberWantedValue']
        currently_created_pod_number = a_node_filler_status['currentlyCreatedPodNumber']

        if minimum_number_of_pod_to_run is not None:
            # metric has been correctly evaluated
            if currently_created_pod_number < minimum_number_of_pod_to_run and \
                    created_resources['new_created_pods_number'] == 0 and \
                    a_node_filler_status['firstPodsOfNodeNumber'] == 0:
                create_new_first_pods(kubernetes_api_client, 1, a_node_filler['manifest'])
                refresh_node_filler_status(kubernetes_api_client, a_node_filler, False)

            elif currently_created_pod_number > minimum_number_of_pod_to_run:
                remove_supernumerary_nodes(kubernetes_api_client, a_node_filler)
                refresh_node_filler_status(kubernetes_api_client, a_node_filler, False)
            else:
                node_filler_logger.debug("Pod number exactly at minimum wanted")
