from node_filler import all_node_fillers
from type_spec import NodeFillerSpec


def register_new_node_filler(spec: NodeFillerSpec):
    uuid = spec['uuid']
    if uuid not in all_node_fillers.keys():
        all_node_fillers['uuid'] = {
            'spec': spec,
            'namespace': 'fake-ns',
            'status': {}
        }
    else:
        all_node_fillers['uuid']['spec'] = spec


def unregister_node_filter(uuid: str):
    uuid_is_in_registered_node_filler = uuid in all_node_fillers.keys()

    if uuid_is_in_registered_node_filler:
        del all_node_fillers[uuid]


def check_nodes_status():
    pass
