from kubernetes import client as kubernetes_client

from metric import refresh_metric
from node_management import create_new_first_pods, remove_supernumerary_nodes
from type_spec import AllRegisteredNodeFiller

all_node_fillers: AllRegisteredNodeFiller = {}


def update_node_fillers(kubernetes_api_client: kubernetes_client):
    for a_node_filler in all_node_fillers.values():
        a_node_filler_manifest = a_node_filler['manifest']

        refresh_metric(a_node_filler)
        minimum_number_of_pod_to_run = a_node_filler['status']['minimum_pod_number_wanted_value']
        currently_running_pod_number = a_node_filler['status']['currently_running_pod_number']

        if minimum_number_of_pod_to_run is None:
            # metric has not been correctly evaluated yet
            continue

        if currently_running_pod_number is None or currently_running_pod_number < minimum_number_of_pod_to_run:
            create_new_first_pods(kubernetes_api_client, 1, a_node_filler_manifest)
        elif currently_running_pod_number >= minimum_number_of_pod_to_run:
            remove_supernumerary_nodes(kubernetes_api_client)
