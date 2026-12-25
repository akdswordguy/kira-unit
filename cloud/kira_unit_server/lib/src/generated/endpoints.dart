/* AUTOMATICALLY GENERATED CODE DO NOT MODIFY */
/*   To generate run: "serverpod generate"    */

// ignore_for_file: implementation_imports
// ignore_for_file: library_private_types_in_public_api
// ignore_for_file: non_constant_identifier_names
// ignore_for_file: public_member_api_docs
// ignore_for_file: type_literal_in_constant_pattern
// ignore_for_file: use_super_parameters
// ignore_for_file: invalid_use_of_internal_member

// ignore_for_file: no_leading_underscores_for_library_prefixes
import 'package:serverpod/serverpod.dart' as _is;
import '../runs/shared_run_endpoint.dart' as _iai40feb;

class Endpoints extends _is.EndpointDispatch {
  @override
  void initializeEndpoints(_is.Server server) {
    initializeOwnEndpoints(server);
  }

  @override
  void initializeOwnEndpoints(_is.Server server) {
    var endpoints = <String, _is.Endpoint>{
      'sharedRun': _iai40feb.SharedRunEndpoint()
        ..initialize(
          server,
          'sharedRun',
          null,
        ),
    };
    connectors['sharedRun'] = _is.EndpointConnector(
      name: 'sharedRun',
      endpoint: endpoints['sharedRun']!,
      methodConnectors: {
        'share': _is.MethodConnector(
          name: 'share',
          params: {
            'module': _is.ParameterDescription(
              name: 'module',
              type: _is.getType<String>(),
              nullable: false,
            ),
            'model': _is.ParameterDescription(
              name: 'model',
              type: _is.getType<String>(),
              nullable: false,
            ),
            'requirementsMet': _is.ParameterDescription(
              name: 'requirementsMet',
              type: _is.getType<int>(),
              nullable: false,
            ),
            'requirementsTotal': _is.ParameterDescription(
              name: 'requirementsTotal',
              type: _is.getType<int>(),
              nullable: false,
            ),
            'content': _is.ParameterDescription(
              name: 'content',
              type: _is.getType<String>(),
              nullable: false,
            ),
          },
          call:
              (
                _is.Session session,
                Map<String, dynamic> params,
              ) async =>
                  (endpoints['sharedRun'] as _iai40feb.SharedRunEndpoint).share(
                    session,
                    module: params['module'],
                    model: params['model'],
                    requirementsMet: params['requirementsMet'],
                    requirementsTotal: params['requirementsTotal'],
                    content: params['content'],
                  ),
        ),
        'open': _is.MethodConnector(
          name: 'open',
          params: {
            'publicId': _is.ParameterDescription(
              name: 'publicId',
              type: _is.getType<_is.UuidValue>(),
              nullable: false,
            ),
          },
          call:
              (
                _is.Session session,
                Map<String, dynamic> params,
              ) async =>
                  (endpoints['sharedRun'] as _iai40feb.SharedRunEndpoint).open(
                    session,
                    params['publicId'],
                  ),
        ),
        'delete': _is.MethodConnector(
          name: 'delete',
          params: {
            'publicId': _is.ParameterDescription(
              name: 'publicId',
              type: _is.getType<_is.UuidValue>(),
              nullable: false,
            ),
            'deleteToken': _is.ParameterDescription(
              name: 'deleteToken',
              type: _is.getType<String>(),
              nullable: false,
            ),
          },
          call:
              (
                _is.Session session,
                Map<String, dynamic> params,
              ) async => (endpoints['sharedRun'] as _iai40feb.SharedRunEndpoint)
                  .delete(
                    session,
                    params['publicId'],
                    params['deleteToken'],
                  ),
        ),
      },
    );
  }
}
