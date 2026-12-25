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

/// A test run that someone chose to share. Nothing is stored unless they press Share.
abstract class SharedRun
    implements _isc.SerializableModel, _isc.ProtocolSerialization {
  SharedRun._({
    this.id,
    _isc.UuidValue? publicId,
    required this.module,
    required this.model,
    required this.requirementsMet,
    required this.requirementsTotal,
    required this.content,
    DateTime? createdAt,
  }) : publicId = publicId ?? const _isc.Uuid().v4obj(),
       createdAt = createdAt ?? DateTime.now();

  factory SharedRun({
    int? id,
    _isc.UuidValue? publicId,
    required String module,
    required String model,
    required int requirementsMet,
    required int requirementsTotal,
    required String content,
    DateTime? createdAt,
  }) = _SharedRunImpl;

  factory SharedRun.fromJson(Map<String, dynamic> jsonSerialization) {
    return SharedRun(
      id: jsonSerialization['id'] as int?,
      publicId: jsonSerialization['publicId'] == null
          ? null
          : _isc.UuidValueJsonExtension.fromJson(jsonSerialization['publicId']),
      module: jsonSerialization['module'] as String,
      model: jsonSerialization['model'] as String,
      requirementsMet: jsonSerialization['requirementsMet'] as int,
      requirementsTotal: jsonSerialization['requirementsTotal'] as int,
      content: jsonSerialization['content'] as String,
      createdAt: jsonSerialization['createdAt'] == null
          ? null
          : _isc.DateTimeJsonExtension.fromJson(jsonSerialization['createdAt']),
    );
  }

  /// The database id, set if the object has been inserted into the
  /// database or if it has been fetched from the database. Otherwise,
  /// the id will be null.
  int? id;

  /// Random, unguessable ID used in the link.
  _isc.UuidValue publicId;

  /// The module that was tested, for example late_fee.
  String module;

  /// What wrote the tests: a model name, or "prepared example".
  String model;

  int requirementsMet;

  int requirementsTotal;

  /// The code, description and results as JSON, drawn by the web page.
  String content;

  DateTime createdAt;

  /// Returns a shallow copy of this [SharedRun]
  /// with some or all fields replaced by the given arguments.
  @_isc.useResult
  SharedRun copyWith({
    int? id,
    _isc.UuidValue? publicId,
    String? module,
    String? model,
    int? requirementsMet,
    int? requirementsTotal,
    String? content,
    DateTime? createdAt,
  });
  @override
  Map<String, dynamic> toJson() {
    return {
      '__className__': 'SharedRun',
      if (id != null) 'id': id,
      'publicId': publicId.toJson(),
      'module': module,
      'model': model,
      'requirementsMet': requirementsMet,
      'requirementsTotal': requirementsTotal,
      'content': content,
      'createdAt': createdAt.toJson(),
    };
  }

  @override
  Map<String, dynamic> toJsonForProtocol() {
    return {
      '__className__': 'SharedRun',
      if (id != null) 'id': id,
      'publicId': publicId.toJson(),
      'module': module,
      'model': model,
      'requirementsMet': requirementsMet,
      'requirementsTotal': requirementsTotal,
      'content': content,
      'createdAt': createdAt.toJson(),
    };
  }

  @override
  String toString() {
    return _isc.SerializationManager.encode(this);
  }
}

class _Undefined {}

class _SharedRunImpl extends SharedRun {
  _SharedRunImpl({
    int? id,
    _isc.UuidValue? publicId,
    required String module,
    required String model,
    required int requirementsMet,
    required int requirementsTotal,
    required String content,
    DateTime? createdAt,
  }) : super._(
         id: id,
         publicId: publicId,
         module: module,
         model: model,
         requirementsMet: requirementsMet,
         requirementsTotal: requirementsTotal,
         content: content,
         createdAt: createdAt,
       );

  /// Returns a shallow copy of this [SharedRun]
  /// with some or all fields replaced by the given arguments.
  @_isc.useResult
  @override
  SharedRun copyWith({
    Object? id = _Undefined,
    _isc.UuidValue? publicId,
    String? module,
    String? model,
    int? requirementsMet,
    int? requirementsTotal,
    String? content,
    DateTime? createdAt,
  }) {
    return SharedRun(
      id: id is int? ? id : this.id,
      publicId: publicId ?? this.publicId,
      module: module ?? this.module,
      model: model ?? this.model,
      requirementsMet: requirementsMet ?? this.requirementsMet,
      requirementsTotal: requirementsTotal ?? this.requirementsTotal,
      content: content ?? this.content,
      createdAt: createdAt ?? this.createdAt,
    );
  }
}
