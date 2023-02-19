from kubernetes_hooks import register_new_node_filler
from node_filler import update_node_fillers
from type_spec import NodeFillerManifest

node_filler_manifest_test: NodeFillerManifest = {
    'name': 'a-first-nodefiller',
    'uid': '3615-c0c0',
    'namespace': 'louis-empty-ns',

    'spec': {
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
}


def test_full_process():
    from kubernetes import client, config

    config.load_kube_config()

    register_new_node_filler(node_filler_manifest_test)
    update_node_fillers(client)
