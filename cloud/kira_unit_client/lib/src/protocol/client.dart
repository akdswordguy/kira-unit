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
import 'dart:async' as _ida;
import 'package:http/http.dart' as _i85jenna;
import 'package:kira_unit_client/src/protocol/runs/share_receipt.dart'
    as _ib25fvk3;
import 'package:kira_unit_client/src/protocol/runs/shared_run.dart'
    as _ikfkq1jd;
import 'package:serverpod_client/serverpod_client.dart' as _isc;
import 'protocol.dart' as _il2as5qe;

/// Stores and returns runs that people choose to share.
///
/// The server never runs submitted code. It only keeps text, and the page draws that
/// text without executing it.
/// {@category Endpoint}
class EndpointSharedRun extends _isc.EndpointRef {
  EndpointSharedRun(_isc.EndpointCaller caller) : super(caller);

  @override
  String get name => 'sharedRun';

  /// Stores a run and returns its link ID and the token that can delete it.
  _ida.Future<_ib25fvk3.ShareReceipt> share({
    required String module,
    required String model,
    required int requirementsMet,
    required int requirementsTotal,
    required String content,
  }) => caller.callServerEndpoint<_ib25fvk3.ShareReceipt>(
    'sharedRun',
    'share',
    {
      'module': module,
      'model': model,
      'requirementsMet': requirementsMet,
      'requirementsTotal': requirementsTotal,
      'content': content,
    },
  );

  /// The shared run behind a link, or null if it does not exist or was deleted.
  _ida.Future<_ikfkq1jd.SharedRun?> open(_isc.UuidValue publicId) =>
      caller.callServerEndpoint<_ikfkq1jd.SharedRun?>(
        'sharedRun',
        'open',
        {'publicId': publicId},
      );

  /// Deletes a run. Returns false if the run is gone or the token is not its own.
  _ida.Future<bool> delete(
    _isc.UuidValue publicId,
    String deleteToken,
  ) => caller.callServerEndpoint<bool>(
    'sharedRun',
    'delete',
    {
      'publicId': publicId,
      'deleteToken': deleteToken,
    },
  );
}

class Client extends _isc.ServerpodClientShared {
  Client(
    String host, {
    dynamic securityContext,
    Duration? streamingConnectionTimeout,
    Duration? connectionTimeout,
    Function(
      _isc.MethodCallContext,
      Object,
      StackTrace,
    )?
    onFailedCall,
    Function(_isc.MethodCallContext)? onSucceededCall,
    bool? disconnectStreamsOnLostInternetConnection,
    _i85jenna.Client? httpClientOverride,
  }) : super(
         host,
         _il2as5qe.Protocol(),
         securityContext: securityContext,
         streamingConnectionTimeout: streamingConnectionTimeout,
         connectionTimeout: connectionTimeout,
         onFailedCall: onFailedCall,
         onSucceededCall: onSucceededCall,
         disconnectStreamsOnLostInternetConnection:
             disconnectStreamsOnLostInternetConnection,
         httpClientOverride: httpClientOverride,
       );

  late final EndpointSharedRun sharedRun = EndpointSharedRun(this);

  @override
  Map<String, _isc.EndpointRef> get endpointRefLookup => {
    'sharedRun': sharedRun,
  };

  @override
  Map<String, _isc.ModuleEndpointCaller> get moduleLookup => {};
}
