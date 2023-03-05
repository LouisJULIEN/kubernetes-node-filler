import kopf

from constants import NODE_FILLER_API_GROUP, NODE_FILLER_RESOURCE_NAME, NODE_FILLER_API_VERSION
from node_filler import adjust_pod_number_for_one_node_fillers, delete_node_filler_resources

from kubernetes_client import client
from node_management import empty_node


@kopf.timer(NODE_FILLER_API_GROUP, NODE_FILLER_API_VERSION, NODE_FILLER_RESOURCE_NAME, idle=10)
def update_a_node_filler(body, **kwargs):
    adjust_pod_number_for_one_node_fillers(client, body)


@kopf.on.delete(NODE_FILLER_API_GROUP, NODE_FILLER_API_VERSION, NODE_FILLER_RESOURCE_NAME)
def on_delete_node_filler(body, **kwargs):
    delete_node_filler_resources(client, body)


@kopf.on.delete('node')
def on_delete_node(name, **kwargs):
    empty_node(client, name)
