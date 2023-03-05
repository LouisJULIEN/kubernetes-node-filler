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

    a_node_filler_status['currently_created_pod_number'] = len(pods_managed_by_node_filler)
    a_node_filler_status['first_pods_of_node_number'] = len(kubernetes_api_client.CoreV1Api().list_namespaced_pod(
        node_filler_namespace, label_selector=f"{LABEL_NAME_FIRST_OF_NEW_NODE}=true").items)

    node_managed_by_node_filler = {p.spec.node_name for p in pods_managed_by_node_filler}
    # node_managed_by_node_filler is a set to remove duplicates
    if None in node_managed_by_node_filler:
        node_managed_by_node_filler.remove(None)
    a_node_filler_status['managed_nodes'] = list(node_managed_by_node_filler)

    if refresh_metric:
        metric_evaluation = get_node_filler_metric_value(a_node_filler, kubernetes_api_client)
        a_node_filler_status = dict(a_node_filler_status, **metric_evaluation)

    a_node_filler['status'] = a_node_filler_status
    # patch custom resource status in kubernetes


def adjust_pod_number_for_all_node_fillers(kubernetes_api_client: kubernetes_client):
    for a_node_filler in all_node_fillers.values():
        node_filler_logger.info(f'Looking at node filler {a_node_filler["manifest"]["name"]}'
                                f' in namespace {a_node_filler["manifest"]["namespace"]}')

        refresh_node_filler_status(kubernetes_api_client, a_node_filler, refresh_metric=True)

        a_node_filler_manifest = a_node_filler['manifest']
        a_node_filler_status: NodeFillerStatus = a_node_filler['status']

        minimum_number_of_pod_to_run = a_node_filler_status['minimum_pod_number_wanted_value']
        currently_created_pod_number = a_node_filler_status['currently_created_pod_number']

        if minimum_number_of_pod_to_run is not None:
            # metric has been correctly evaluated
            if currently_created_pod_number is None or currently_created_pod_number < minimum_number_of_pod_to_run:
                created_resources = find_and_fill_created_nodes(kubernetes_api_client, a_node_filler['manifest'])

                if created_resources['new_created_pods_number'] == 0 and \
                        a_node_filler_status['first_pods_of_node_number'] == 0:
                    create_new_first_pods(kubernetes_api_client, 1, a_node_filler_manifest)

                refresh_node_filler_status(kubernetes_api_client, a_node_filler, False)

            elif currently_created_pod_number >= minimum_number_of_pod_to_run:
                remove_supernumerary_nodes(kubernetes_api_client, a_node_filler)
                refresh_node_filler_status(kubernetes_api_client, a_node_filler, False)

        node_filler_logger.debug(a_node_filler_status)
