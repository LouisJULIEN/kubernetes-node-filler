from kubernetes_hooks import register_new_node_filler
from node_filler import adjust_pod_number_for_all_node_fillers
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
                        'ports': [{'containerPort': 80}],
                        'resources': {
                            'requests': {
                                'cpu': '10000m',
                                'memory': '8Mi'
                            }
                        }
                    }],
                }
            }
        },

        'nodes': {
            'minNumber': 0,
            'maxNumber': 3,
            'resourceReservedPerNode': {
                'cpu': '5000m',
                'memory': '5M',
                "pods": 0
            }
        },

        'metric': {
            'name': 'global-workload',
            'namespace': 'jinko-staging',
            'multiplyingFactor': 0.5,
            'metricTypePlural': 'DatadogMetrics',
            'resourceApiVersion': 'datadoghq.com/v1alpha1'
        },
    }
}


def full_process():
    from kubernetes import client, config

    config.load_kube_config()

    register_new_node_filler(node_filler_manifest_test)
    adjust_pod_number_for_all_node_fillers(client)
    adjust_pod_number_for_all_node_fillers(client)
    adjust_pod_number_for_all_node_fillers(client)


if __name__ == '__main__':
    full_process()
