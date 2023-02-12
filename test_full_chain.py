from kubernetes_hooks import register_new_node_filler
from node_filler import update_node_fillers
from type_spec import NodeFillerSpec

node_filler_spec_test: NodeFillerSpec = {
    'uuid': 'ab12-c0c0',

    'podTemplate': {
        'template': {
            'metadata': {
                'labels': {'pipo': 'test'},
                'annotations': {},
            },
            'spec': {
                'containers': [{
                    'name': 'webserver',
                    'image': 'nginx:latest',
                    'ports': [{'containerPort': 80}]}]
            }
        }
    },

    'nodes': {
        'minNumber': 0,
        'maxNumber': 3,
        'resourceReservedPerNode': {
            'cpu': '10m',
            'memory': '5M',
        }
    },

    'metric': {
        'name': 'this-is-fake',
        'multiplyingFactor': 0.5,
    },
}


def test_full_process():
    register_new_node_filler(node_filler_spec_test)
    update_node_fillers(id)
