import 'dart:convert';
import 'dart:math';

import 'package:crypto/crypto.dart';
import 'package:serverpod/serverpod.dart';

import '../generated/protocol.dart';

/// Stores and returns runs that people choose to share.
///
/// The server never runs submitted code. It only keeps text, and the page draws that
/// text without executing it.
class SharedRunEndpoint extends Endpoint {
  static const maxContentLength = 200 * 1024;

  /// The site has no accounts, so this caps how fast anyone can fill the database.
  static const maxSharesPerHour = 120;

  /// Stores a run and returns its link ID and the token that can delete it.
  Future<ShareReceipt> share(
    Session session, {
    required String module,
    required String model,
    required int requirementsMet,
    required int requirementsTotal,
    required String content,
  }) async {
    if (content.length > maxContentLength) {
      throw ShareException(message: 'This run is too large to share.');
    }
    if (!_isRun(content) ||
        module.isEmpty ||
        module.length > 100 ||
        model.length > 100 ||
        requirementsMet < 0 ||
        requirementsMet > requirementsTotal) {
      throw ShareException(message: 'This does not look like a KIRA.UNIT run.');
    }
    final hourAgo = DateTime.now().toUtc().subtract(const Duration(hours: 1));
    final recent = await SharedRun.db.count(
      session,
      where: (t) => t.createdAt > hourAgo,
    );
    if (recent >= maxSharesPerHour) {
      throw ShareException(
        message: 'Too many runs were shared in the last hour. Try again later.',
      );
    }

    final token = _newToken();
    final row = await SharedRun.db.insertRow(
      session,
      SharedRun(
        module: module,
        model: model,
        requirementsMet: requirementsMet,
        requirementsTotal: requirementsTotal,
        content: content,
        deleteTokenHash: _hash(token),
      ),
    );
    return ShareReceipt(publicId: row.publicId, deleteToken: token);
  }

  /// The shared run behind a link, or null if it does not exist or was deleted.
  Future<SharedRun?> open(Session session, UuidValue publicId) {
    return SharedRun.db.findFirstRow(
      session,
      where: (t) => t.publicId.equals(publicId),
    );
  }

  /// Deletes a run. Returns false if the run is gone or the token is not its own.
  Future<bool> delete(
    Session session,
    UuidValue publicId,
    String deleteToken,
  ) async {
    final deleted = await SharedRun.db.deleteWhere(
      session,
      where: (t) =>
          t.publicId.equals(publicId) &
          t.deleteTokenHash.equals(_hash(deleteToken)),
    );
    return deleted.isNotEmpty;
  }

  static bool _isRun(String content) {
    try {
      final decoded = jsonDecode(content);
      return decoded is Map && decoded['view'] is Map && decoded['form'] is Map;
    } on FormatException {
      return false;
    }
  }

  static String _newToken() {
    final random = Random.secure();
    return base64Url.encode(List.generate(24, (_) => random.nextInt(256)));
  }

  static String _hash(String token) =>
      sha256.convert(utf8.encode(token)).toString();
}
