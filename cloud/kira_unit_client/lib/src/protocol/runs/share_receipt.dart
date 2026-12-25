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
import 'package:serverpod_client/serverpod_client.dart' as _isc;

/// Returned once, to the person who shared a run.
abstract class ShareReceipt
    implements _isc.SerializableModel, _isc.ProtocolSerialization {
  ShareReceipt._({
    required this.publicId,
    required this.deleteToken,
  });

  factory ShareReceipt({
    required _isc.UuidValue publicId,
    required String deleteToken,
  }) = _ShareReceiptImpl;

  factory ShareReceipt.fromJson(Map<String, dynamic> jsonSerialization) {
    return ShareReceipt(
      publicId: _isc.UuidValueJsonExtension.fromJson(
        jsonSerialization['publicId'],
      ),
      deleteToken: jsonSerialization['deleteToken'] as String,
    );
  }

  _isc.UuidValue publicId;

  /// Needed to delete the run. Only its hash is stored.
  String deleteToken;

  /// Returns a shallow copy of this [ShareReceipt]
  /// with some or all fields replaced by the given arguments.
  @_isc.useResult
  ShareReceipt copyWith({
    _isc.UuidValue? publicId,
    String? deleteToken,
  });
  @override
  Map<String, dynamic> toJson() {
    return {
      '__className__': 'ShareReceipt',
      'publicId': publicId.toJson(),
      'deleteToken': deleteToken,
    };
  }

  @override
  Map<String, dynamic> toJsonForProtocol() {
    return {
      '__className__': 'ShareReceipt',
      'publicId': publicId.toJson(),
      'deleteToken': deleteToken,
    };
  }

  @override
  String toString() {
    return _isc.SerializationManager.encode(this);
  }
}

class _ShareReceiptImpl extends ShareReceipt {
  _ShareReceiptImpl({
    required _isc.UuidValue publicId,
    required String deleteToken,
  }) : super._(
         publicId: publicId,
         deleteToken: deleteToken,
       );

  /// Returns a shallow copy of this [ShareReceipt]
  /// with some or all fields replaced by the given arguments.
  @_isc.useResult
  @override
  ShareReceipt copyWith({
    _isc.UuidValue? publicId,
    String? deleteToken,
  }) {
    return ShareReceipt(
      publicId: publicId ?? this.publicId,
      deleteToken: deleteToken ?? this.deleteToken,
    );
  }
}
