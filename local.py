from type_spec import NodeFillerSpec


config: NodeFillerSpec = {
    'nodes': {
        'minNumber': 0,
        'maxNumber': 3,
        'resourceReservedPerNode': {
            'cpu': '10m',
            'memory': '5M',
        }
    }
}
