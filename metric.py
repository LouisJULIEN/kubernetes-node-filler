from datetime import datetime

from type_spec import RegisteredNodeFiller


def refresh_metric(a_node_filler: RegisteredNodeFiller):
    metric_name = a_node_filler['manifest']['spec']['metric']['name']
    metric_multiplying_factor = a_node_filler['manifest']['spec']['metric']['multiplyingFactor']

    metric_value = 4  # TODO: code this for real

    a_node_filler['status']['metric_value'] = metric_value
    a_node_filler['status']['minimum_pod_number_wanted_value'] = round(metric_value * metric_multiplying_factor)
    a_node_filler['status']['metric_last_evaluated_at'] = datetime.now().isoformat()
