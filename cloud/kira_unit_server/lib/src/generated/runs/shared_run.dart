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
import 'package:serverpod/serverpod.dart' as _is;

/// A test run that someone chose to share. Nothing is stored unless they press Share.
abstract class SharedRun
    implements _is.TableRow<int?>, _is.ProtocolSerialization {
  SharedRun._({
    this.id,
    _is.UuidValue? publicId,
    required this.module,
    required this.model,
    required this.requirementsMet,
    required this.requirementsTotal,
    required this.content,
    this.deleteTokenHash,
    DateTime? createdAt,
  }) : publicId = publicId ?? const _is.Uuid().v4obj(),
       createdAt = createdAt ?? DateTime.now();

  factory SharedRun({
    int? id,
    _is.UuidValue? publicId,
    required String module,
    required String model,
    required int requirementsMet,
    required int requirementsTotal,
    required String content,
    String? deleteTokenHash,
    DateTime? createdAt,
  }) = _SharedRunImpl;

  factory SharedRun.fromJson(Map<String, dynamic> jsonSerialization) {
    return SharedRun(
      id: jsonSerialization['id'] as int?,
      publicId: jsonSerialization['publicId'] == null
          ? null
          : _is.UuidValueJsonExtension.fromJson(jsonSerialization['publicId']),
      module: jsonSerialization['module'] as String,
      model: jsonSerialization['model'] as String,
      requirementsMet: jsonSerialization['requirementsMet'] as int,
      requirementsTotal: jsonSerialization['requirementsTotal'] as int,
      content: jsonSerialization['content'] as String,
      deleteTokenHash: jsonSerialization['deleteTokenHash'] as String?,
      createdAt: jsonSerialization['createdAt'] == null
          ? null
          : _is.DateTimeJsonExtension.fromJson(jsonSerialization['createdAt']),
    );
  }

  static final t = SharedRunTable();

  static const db = SharedRunRepository._();

  @override
  int? id;

  /// Random, unguessable ID used in the link.
  _is.UuidValue publicId;

  /// The module that was tested, for example late_fee.
  String module;

  /// What wrote the tests: a model name, or "prepared example".
  String model;

  int requirementsMet;

  int requirementsTotal;

  /// The code, description and results as JSON, drawn by the web page.
  String content;

  /// SHA-256 of the token that lets the person who shared the run delete it.
  String? deleteTokenHash;

  DateTime createdAt;

  @override
  _is.Table<int?> get table => t;

  /// Returns a shallow copy of this [SharedRun]
  /// with some or all fields replaced by the given arguments.
  @_is.useResult
  SharedRun copyWith({
    int? id,
    _is.UuidValue? publicId,
    String? module,
    String? model,
    int? requirementsMet,
    int? requirementsTotal,
    String? content,
    String? deleteTokenHash,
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
      if (deleteTokenHash != null) 'deleteTokenHash': deleteTokenHash,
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

  static SharedRunInclude include() {
    return SharedRunInclude._();
  }

  static SharedRunIncludeList includeList({
    _is.WhereExpressionBuilder<SharedRunTable>? where,
    int? limit,
    int? offset,
    _is.OrderByBuilder<SharedRunTable>? orderBy,
    _is.OrderByListBuilder<SharedRunTable>? orderByList,
    SharedRunInclude? include,
  }) {
    return SharedRunIncludeList._(
      where: where,
      limit: limit,
      offset: offset,
      orderBy: orderBy?.call(SharedRun.t),
      orderByList: orderByList?.call(SharedRun.t),
      include: include,
    );
  }

  @override
  String toString() {
    return _is.SerializationManager.encode(this);
  }
}

class _Undefined {}

class _SharedRunImpl extends SharedRun {
  _SharedRunImpl({
    int? id,
    _is.UuidValue? publicId,
    required String module,
    required String model,
    required int requirementsMet,
    required int requirementsTotal,
    required String content,
    String? deleteTokenHash,
    DateTime? createdAt,
  }) : super._(
         id: id,
         publicId: publicId,
         module: module,
         model: model,
         requirementsMet: requirementsMet,
         requirementsTotal: requirementsTotal,
         content: content,
         deleteTokenHash: deleteTokenHash,
         createdAt: createdAt,
       );

  /// Returns a shallow copy of this [SharedRun]
  /// with some or all fields replaced by the given arguments.
  @_is.useResult
  @override
  SharedRun copyWith({
    Object? id = _Undefined,
    _is.UuidValue? publicId,
    String? module,
    String? model,
    int? requirementsMet,
    int? requirementsTotal,
    String? content,
    Object? deleteTokenHash = _Undefined,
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
      deleteTokenHash: deleteTokenHash is String?
          ? deleteTokenHash
          : this.deleteTokenHash,
      createdAt: createdAt ?? this.createdAt,
    );
  }
}

class SharedRunUpdateTable extends _is.UpdateTable<SharedRunTable> {
  SharedRunUpdateTable(super.table);

  _is.ColumnValue<_is.UuidValue, _is.UuidValue> publicId(_is.UuidValue value) =>
      _is.ColumnValue(
        table.publicId,
        value,
      );

  _is.ColumnValue<String, String> module(String value) => _is.ColumnValue(
    table.module,
    value,
  );

  _is.ColumnValue<String, String> model(String value) => _is.ColumnValue(
    table.model,
    value,
  );

  _is.ColumnValue<int, int> requirementsMet(int value) => _is.ColumnValue(
    table.requirementsMet,
    value,
  );

  _is.ColumnValue<int, int> requirementsTotal(int value) => _is.ColumnValue(
    table.requirementsTotal,
    value,
  );

  _is.ColumnValue<String, String> content(String value) => _is.ColumnValue(
    table.content,
    value,
  );

  _is.ColumnValue<String, String> deleteTokenHash(String? value) =>
      _is.ColumnValue(
        table.deleteTokenHash,
        value,
      );

  _is.ColumnValue<DateTime, DateTime> createdAt(DateTime value) =>
      _is.ColumnValue(
        table.createdAt,
        value,
      );
}

class SharedRunTable extends _is.Table<int?> {
  SharedRunTable({super.tableRelation}) : super(tableName: 'shared_run') {
    updateTable = SharedRunUpdateTable(this);
    publicId = _is.ColumnUuid(
      'publicId',
      this,
      hasDefault: true,
    );
    module = _is.ColumnString(
      'module',
      this,
    );
    model = _is.ColumnString(
      'model',
      this,
    );
    requirementsMet = _is.ColumnInt(
      'requirementsMet',
      this,
    );
    requirementsTotal = _is.ColumnInt(
      'requirementsTotal',
      this,
    );
    content = _is.ColumnString(
      'content',
      this,
    );
    deleteTokenHash = _is.ColumnString(
      'deleteTokenHash',
      this,
    );
    createdAt = _is.ColumnDateTime(
      'createdAt',
      this,
      hasDefault: true,
    );
  }

  late final SharedRunUpdateTable updateTable;

  /// Random, unguessable ID used in the link.
  late final _is.ColumnUuid publicId;

  /// The module that was tested, for example late_fee.
  late final _is.ColumnString module;

  /// What wrote the tests: a model name, or "prepared example".
  late final _is.ColumnString model;

  late final _is.ColumnInt requirementsMet;

  late final _is.ColumnInt requirementsTotal;

  /// The code, description and results as JSON, drawn by the web page.
  late final _is.ColumnString content;

  /// SHA-256 of the token that lets the person who shared the run delete it.
  late final _is.ColumnString deleteTokenHash;

  late final _is.ColumnDateTime createdAt;

  @override
  List<_is.Column> get columns => [
    id,
    publicId,
    module,
    model,
    requirementsMet,
    requirementsTotal,
    content,
    deleteTokenHash,
    createdAt,
  ];
}

class SharedRunInclude extends _is.IncludeObject {
  SharedRunInclude._();

  @override
  Map<String, _is.Include?> get includes => {};

  @override
  _is.Table<int?> get table => SharedRun.t;
}

class SharedRunIncludeList extends _is.IncludeList {
  SharedRunIncludeList._({
    _is.WhereExpressionBuilder<SharedRunTable>? where,
    super.limit,
    super.offset,
    super.orderBy,
    super.orderByList,
    super.include,
  }) {
    super.where = where?.call(SharedRun.t);
  }

  @override
  Map<String, _is.Include?> get includes => include?.includes ?? {};

  @override
  _is.Table<int?> get table => SharedRun.t;
}

class SharedRunRepository {
  const SharedRunRepository._();

  /// Returns a list of [SharedRun]s matching the given query parameters.
  ///
  /// Use [where] to specify which items to include in the return value.
  /// If none is specified, all items will be returned.
  ///
  /// To specify the order of the items use [orderBy] or [orderByList]
  /// when sorting by multiple columns.
  ///
  /// The maximum number of items can be set by [limit]. If no limit is set,
  /// all items matching the query will be returned.
  ///
  /// [offset] defines how many items to skip, after which [limit] (or all)
  /// items are read from the database.
  ///
  /// ```dart
  /// var persons = await Persons.db.find(
  ///   session,
  ///   where: (t) => t.lastName.equals('Jones'),
  ///   orderBy: (t) => t.firstName,
  ///   limit: 100,
  /// );
  /// ```
  Future<List<SharedRun>> find(
    _is.DatabaseSession session, {
    _is.WhereExpressionBuilder<SharedRunTable>? where,
    int? limit,
    int? offset,
    _is.OrderByBuilder<SharedRunTable>? orderBy,
    _is.OrderByListBuilder<SharedRunTable>? orderByList,
    _is.Transaction? transaction,
    _is.LockMode? lockMode,
    _is.LockBehavior? lockBehavior,
  }) async {
    return session.db.find<SharedRun>(
      where: where?.call(SharedRun.t),
      orderBy: orderBy?.call(SharedRun.t),
      orderByList: orderByList?.call(SharedRun.t),
      limit: limit,
      offset: offset,
      transaction: transaction,
      lockMode: lockMode,
      lockBehavior: lockBehavior,
    );
  }

  /// Emits [SharedRun]s matching the given query parameters every time the
  /// source tables are modified.
  ///
  /// Use [where] to specify which items to include in the return value.
  /// If none is specified, all items will be returned.
  ///
  /// To specify the order of the items use [orderBy] or [orderByList]
  /// when sorting by multiple columns.
  ///
  /// The maximum number of items can be set by [limit]. If no limit is set,
  /// all items matching the query will be returned.
  ///
  /// [offset] defines how many items to skip, after which [limit] (or all)
  /// items are read from the database.
  ///
  /// Use [throttle] to specify the minimum interval between queries. It can
  /// also be set to `null`, in which case the stream will only be throttled
  /// when its subscription is paused.
  ///
  /// Source tables are collected from the queried table, [where], [orderBy],
  /// [orderByList], and the [include] graph. [alsoTriggerOnTables] is added
  /// to that set. Pass [Table] instances such as `SharedRun.t`.
  ///
  /// Raw [Expression] SQL is not inspected. Tables referenced only in raw
  /// SQL must be passed via [alsoTriggerOnTables].
  ///
  /// The stream always reads committed state and never joins an ambient
  /// [Transaction]. Emissions for a write fire after that write commits.
  ///
  /// Currently only supported on SQLite. Calling this method on PostgreSQL
  /// throws an [UnsupportedError].
  ///
  /// ```dart
  /// var subscription = Persons.db.watch(
  ///   session,
  ///   where: (t) => t.lastName.equals('Jones'),
  ///   orderBy: (t) => t.firstName,
  ///   limit: 100,
  /// ).listen((persons) {
  ///   // Handle the latest matching rows.
  /// });
  /// ```
  _ida.Stream<List<SharedRun>> watch(
    _is.DatabaseSession session, {
    _is.WhereExpressionBuilder<SharedRunTable>? where,
    int? limit,
    int? offset,
    _is.OrderByBuilder<SharedRunTable>? orderBy,
    _is.OrderByListBuilder<SharedRunTable>? orderByList,
    Duration? throttle = const Duration(milliseconds: 30),
    Iterable<_is.Table>? alsoTriggerOnTables,
  }) {
    return session.db.watch<SharedRun>(
      where: where?.call(SharedRun.t),
      orderBy: orderBy?.call(SharedRun.t),
      orderByList: orderByList?.call(SharedRun.t),
      limit: limit,
      offset: offset,
      throttle: throttle,
      alsoTriggerOnTables: alsoTriggerOnTables,
    );
  }

  /// Returns the first matching [SharedRun] matching the given query parameters.
  ///
  /// Use [where] to specify which items to include in the return value.
  /// If none is specified, all items will be returned.
  ///
  /// To specify the order use [orderBy] or [orderByList]
  /// when sorting by multiple columns.
  ///
  /// [offset] defines how many items to skip, after which the next one will be picked.
  ///
  /// ```dart
  /// var youngestPerson = await Persons.db.findFirstRow(
  ///   session,
  ///   where: (t) => t.lastName.equals('Jones'),
  ///   orderBy: (t) => t.age,
  /// );
  /// ```
  Future<SharedRun?> findFirstRow(
    _is.DatabaseSession session, {
    _is.WhereExpressionBuilder<SharedRunTable>? where,
    int? offset,
    _is.OrderByBuilder<SharedRunTable>? orderBy,
    _is.OrderByListBuilder<SharedRunTable>? orderByList,
    _is.Transaction? transaction,
    _is.LockMode? lockMode,
    _is.LockBehavior? lockBehavior,
  }) async {
    return session.db.findFirstRow<SharedRun>(
      where: where?.call(SharedRun.t),
      orderBy: orderBy?.call(SharedRun.t),
      orderByList: orderByList?.call(SharedRun.t),
      offset: offset,
      transaction: transaction,
      lockMode: lockMode,
      lockBehavior: lockBehavior,
    );
  }

  /// Finds a single [SharedRun] by its [id] or null if no such row exists.
  Future<SharedRun?> findById(
    _is.DatabaseSession session,
    int id, {
    _is.Transaction? transaction,
    _is.LockMode? lockMode,
    _is.LockBehavior? lockBehavior,
  }) async {
    return session.db.findById<SharedRun>(
      id,
      transaction: transaction,
      lockMode: lockMode,
      lockBehavior: lockBehavior,
    );
  }

  /// Inserts all [SharedRun]s in the list and returns the inserted rows.
  ///
  /// The returned [SharedRun]s will have their `id` fields set.
  ///
  /// This is an atomic operation, meaning that if one of the rows fails to
  /// insert, none of the rows will be inserted.
  ///
  /// If [ignoreConflicts] is set to `true`, rows that conflict with existing
  /// rows are silently skipped, and only the successfully inserted rows are
  /// returned.
  ///
  /// If [noReturn] is set to `true`, the inserted rows are not read back from
  /// the database and an empty list is returned. This avoids the overhead of
  /// transferring and deserializing the rows when the result is not needed.
  Future<List<SharedRun>> insert(
    _is.DatabaseSession session,
    List<SharedRun> rows, {
    _is.Transaction? transaction,
    bool ignoreConflicts = false,
    bool noReturn = false,
  }) async {
    return session.db.insert<SharedRun>(
      rows,
      transaction: transaction,
      ignoreConflicts: ignoreConflicts,
      noReturn: noReturn,
    );
  }

  /// Inserts a single [SharedRun] and returns the inserted row.
  ///
  /// The returned [SharedRun] will have its `id` field set.
  Future<SharedRun> insertRow(
    _is.DatabaseSession session,
    SharedRun row, {
    _is.Transaction? transaction,
  }) async {
    return session.db.insertRow<SharedRun>(
      row,
      transaction: transaction,
    );
  }

  /// Upserts all [SharedRun]s in the list and returns the resulting rows.
  ///
  /// If a row conflicts on the given [conflictColumns], the existing row is
  /// updated with the new values. Otherwise, a new row is inserted.
  ///
  /// If [updateColumns] is provided, only those columns will be updated on
  /// conflict. If null, all non-conflict, non-id columns are updated.
  ///
  /// If [updateWhere] is provided, the update only applies to rows matching the
  /// given expression. Conflicting rows that don't match are skipped and not
  /// returned, so the resulting list may be shorter than [rows].
  ///
  /// The returned [SharedRun]s will have their `id` fields set.
  ///
  /// This is an atomic operation, meaning that if one of the rows fails,
  /// none of the rows will be affected.
  ///
  /// If [noReturn] is set to `true`, the resulting rows are not read back from
  /// the database and an empty list is returned. This avoids the overhead of
  /// transferring and deserializing the rows when the result is not needed.
  Future<List<SharedRun>> upsert(
    _is.DatabaseSession session,
    List<SharedRun> rows, {
    required _is.ColumnSelections<SharedRunTable> conflictColumns,
    _is.ColumnSelections<SharedRunTable>? updateColumns,
    _is.WhereExpressionBuilder<SharedRunTable>? updateWhere,
    _is.Transaction? transaction,
    bool noReturn = false,
  }) async {
    return session.db.upsert<SharedRun>(
      rows,
      conflictColumns: conflictColumns(SharedRun.t),
      updateColumns: updateColumns?.call(SharedRun.t),
      updateWhere: updateWhere?.call(SharedRun.t),
      transaction: transaction,
      noReturn: noReturn,
    );
  }

  /// Upserts a single [SharedRun] and returns the resulting row.
  ///
  /// If the row conflicts on the given [conflictColumns], the existing row is
  /// updated. Otherwise, a new row is inserted.
  ///
  /// If [updateColumns] is provided, only those columns will be updated on
  /// conflict. If null, all non-conflict, non-id columns are updated.
  ///
  /// If [updateWhere] is provided, the update only applies when the existing
  /// row matches the expression. Returns `null` if no row was affected — for
  /// example when [updateWhere] does not match the conflicting row.
  ///
  /// The returned [SharedRun] will have its `id` field set.
  Future<SharedRun?> upsertRow(
    _is.DatabaseSession session,
    SharedRun row, {
    required _is.ColumnSelections<SharedRunTable> conflictColumns,
    _is.ColumnSelections<SharedRunTable>? updateColumns,
    _is.WhereExpressionBuilder<SharedRunTable>? updateWhere,
    _is.Transaction? transaction,
  }) async {
    return session.db.upsertRow<SharedRun>(
      row,
      conflictColumns: conflictColumns(SharedRun.t),
      updateColumns: updateColumns?.call(SharedRun.t),
      updateWhere: updateWhere?.call(SharedRun.t),
      transaction: transaction,
    );
  }

  /// Updates all [SharedRun]s in the list and returns the updated rows. If
  /// [columns] is provided, only those columns will be updated. Defaults to
  /// all columns.
  /// This is an atomic operation, meaning that if one of the rows fails to
  /// update, none of the rows will be updated.
  ///
  /// If [noReturn] is set to `true`, the updated rows are not read back from
  /// the database and an empty list is returned. This avoids the overhead of
  /// transferring and deserializing the rows when the result is not needed.
  Future<List<SharedRun>> update(
    _is.DatabaseSession session,
    List<SharedRun> rows, {
    _is.ColumnSelections<SharedRunTable>? columns,
    _is.Transaction? transaction,
    bool noReturn = false,
  }) async {
    return session.db.update<SharedRun>(
      rows,
      columns: columns?.call(SharedRun.t),
      transaction: transaction,
      noReturn: noReturn,
    );
  }

  /// Updates a single [SharedRun]. The row needs to have its id set.
  /// Optionally, a list of [columns] can be provided to only update those
  /// columns. Defaults to all columns.
  Future<SharedRun> updateRow(
    _is.DatabaseSession session,
    SharedRun row, {
    _is.ColumnSelections<SharedRunTable>? columns,
    _is.Transaction? transaction,
  }) async {
    return session.db.updateRow<SharedRun>(
      row,
      columns: columns?.call(SharedRun.t),
      transaction: transaction,
    );
  }

  /// Updates a single [SharedRun] by its [id] with the specified [columnValues].
  /// Returns the updated row or null if no row with the given id exists.
  Future<SharedRun?> updateById(
    _is.DatabaseSession session,
    int id, {
    required _is.ColumnValueListBuilder<SharedRunUpdateTable> columnValues,
    _is.Transaction? transaction,
  }) async {
    return session.db.updateById<SharedRun>(
      id,
      columnValues: columnValues(SharedRun.t.updateTable),
      transaction: transaction,
    );
  }

  /// Updates all [SharedRun]s matching the [where] expression with the specified [columnValues].
  /// Returns the list of updated rows.
  ///
  /// If [noReturn] is set to `true`, the updated rows are not read back from
  /// the database and an empty list is returned. This avoids the overhead of
  /// transferring and deserializing the rows when the result is not needed.
  Future<List<SharedRun>> updateWhere(
    _is.DatabaseSession session, {
    required _is.ColumnValueListBuilder<SharedRunUpdateTable> columnValues,
    required _is.WhereExpressionBuilder<SharedRunTable> where,
    int? limit,
    int? offset,
    _is.OrderByBuilder<SharedRunTable>? orderBy,
    _is.OrderByListBuilder<SharedRunTable>? orderByList,
    _is.Transaction? transaction,
    bool noReturn = false,
  }) async {
    return session.db.updateWhere<SharedRun>(
      columnValues: columnValues(SharedRun.t.updateTable),
      where: where(SharedRun.t),
      limit: limit,
      offset: offset,
      orderBy: orderBy?.call(SharedRun.t),
      orderByList: orderByList?.call(SharedRun.t),
      transaction: transaction,
      noReturn: noReturn,
    );
  }

  /// Deletes all [SharedRun]s in the list and returns the deleted rows.
  ///
  /// To specify the order of the returned rows use [orderBy] or [orderByList]
  /// when sorting by multiple columns.
  ///
  /// This is an atomic operation, meaning that if one of the rows fail to
  /// be deleted, none of the rows will be deleted.
  ///
  /// If [noReturn] is set to `true`, the deleted rows are not read back from
  /// the database and an empty list is returned. This avoids the overhead of
  /// transferring and deserializing the rows when the result is not needed.
  Future<List<SharedRun>> delete(
    _is.DatabaseSession session,
    List<SharedRun> rows, {
    _is.OrderByBuilder<SharedRunTable>? orderBy,
    _is.OrderByListBuilder<SharedRunTable>? orderByList,
    _is.Transaction? transaction,
    bool noReturn = false,
  }) async {
    return session.db.delete<SharedRun>(
      rows,
      orderBy: orderBy?.call(SharedRun.t),
      orderByList: orderByList?.call(SharedRun.t),
      transaction: transaction,
      noReturn: noReturn,
    );
  }

  /// Deletes a single [SharedRun].
  Future<SharedRun> deleteRow(
    _is.DatabaseSession session,
    SharedRun row, {
    _is.Transaction? transaction,
  }) async {
    return session.db.deleteRow<SharedRun>(
      row,
      transaction: transaction,
    );
  }

  /// Deletes all rows matching the [where] expression.
  ///
  /// To specify the order of the returned rows use [orderBy] or [orderByList]
  /// when sorting by multiple columns.
  ///
  /// If [noReturn] is set to `true`, the deleted rows are not read back from
  /// the database and an empty list is returned. This avoids the overhead of
  /// transferring and deserializing the rows when the result is not needed.
  Future<List<SharedRun>> deleteWhere(
    _is.DatabaseSession session, {
    required _is.WhereExpressionBuilder<SharedRunTable> where,
    _is.OrderByBuilder<SharedRunTable>? orderBy,
    _is.OrderByListBuilder<SharedRunTable>? orderByList,
    _is.Transaction? transaction,
    bool noReturn = false,
  }) async {
    return session.db.deleteWhere<SharedRun>(
      where: where(SharedRun.t),
      orderBy: orderBy?.call(SharedRun.t),
      orderByList: orderByList?.call(SharedRun.t),
      transaction: transaction,
      noReturn: noReturn,
    );
  }

  /// Counts the number of rows matching the [where] expression. If omitted,
  /// will return the count of all rows in the table.
  Future<int> count(
    _is.DatabaseSession session, {
    _is.WhereExpressionBuilder<SharedRunTable>? where,
    int? limit,
    _is.Transaction? transaction,
  }) async {
    return session.db.count<SharedRun>(
      where: where?.call(SharedRun.t),
      limit: limit,
      transaction: transaction,
    );
  }

  /// Acquires row-level locks on [SharedRun] rows matching the [where] expression.
  Future<void> lockRows(
    _is.DatabaseSession session, {
    required _is.WhereExpressionBuilder<SharedRunTable> where,
    required _is.LockMode lockMode,
    required _is.Transaction transaction,
    _is.LockBehavior lockBehavior = _is.LockBehavior.wait,
  }) async {
    return session.db.lockRows<SharedRun>(
      where: where(SharedRun.t),
      lockMode: lockMode,
      lockBehavior: lockBehavior,
      transaction: transaction,
    );
  }
}
