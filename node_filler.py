from kubernetes import client as kubernetes_client

from logger import node_filler_logger
from metric import refresh_metric
from node_management import create_new_first_pods, remove_supernumerary_nodes, find_and_fill_created_nodes
from type_spec import AllRegisteredNodeFiller, NodeFillerStatus

all_node_fillers: AllRegisteredNodeFiller = {}


def update_node_fillers(kubernetes_api_client: kubernetes_client):
    for a_node_filler in all_node_fillers.values():
        node_filler_logger.info(f'Looking at node filler {a_node_filler["manifest"]["name"]}'
                                f'on namespace {a_node_filler["manifest"]["namespace"]}')

        a_node_filler_manifest = a_node_filler['manifest']
        a_node_filler_status: NodeFillerStatus = a_node_filler['status']

        metric_evaluation = refresh_metric(a_node_filler, kubernetes_api_client)
        a_node_filler_status = dict(a_node_filler_status, **metric_evaluation)

        minimum_number_of_pod_to_run = a_node_filler_status['minimum_pod_number_wanted_value']
        currently_running_pod_number = a_node_filler_status['currently_running_pod_number']

        if minimum_number_of_pod_to_run is None:
            # metric has not been correctly evaluated yet
            continue

        if currently_running_pod_number is None or currently_running_pod_number < minimum_number_of_pod_to_run:
            registered_resources = find_and_fill_created_nodes(kubernetes_api_client, a_node_filler['manifest'])

            if registered_resources['created_pods_number'] == 0 and \
                    registered_resources['non_attributed_first_pods_number'] == 0:
                registered_resources = create_new_first_pods(kubernetes_api_client, 1, a_node_filler_manifest)

            a_node_filler_status['currently_running_pod_number'] += registered_resources['created_pods_number']
            a_node_filler_status['non_attributed_first_pods_number'] = registered_resources['created_pods_number']
            a_node_filler_status['managed_nodes'] += registered_resources['newly_managed_nodes']

        elif currently_running_pod_number >= minimum_number_of_pod_to_run:
            remove_supernumerary_nodes(kubernetes_api_client)

        node_filler_logger.debug(a_node_filler_status)
