import 'dart:convert';

import 'package:kira_unit_server/src/generated/protocol.dart';
import 'package:kira_unit_server/src/runs/shared_run_endpoint.dart';
import 'package:serverpod/serverpod.dart';
import 'package:test/test.dart';

import 'test_tools/serverpod_test_tools.dart';

void main() {
  withServerpod('Shared runs', (sessionBuilder, endpoints) {
    final content = jsonEncode({
      'view': {'tests': []},
      'form': {'code': 'def f(): ...'},
    });

    Future<ShareReceipt> share({String? body, int met = 3}) =>
        endpoints.sharedRun.share(
          sessionBuilder,
          module: 'late_fee',
          model: 'qwen2.5-coder:7b',
          requirementsMet: met,
          requirementsTotal: 4,
          content: body ?? content,
        );

    test('a shared run can be opened by its link', () async {
      final receipt = await share();
      final run = await endpoints.sharedRun.open(
        sessionBuilder,
        receipt.publicId,
      );
      expect(run?.module, 'late_fee');
      expect(run?.content, content);
    });

    test('the delete token is never sent to readers', () async {
      final receipt = await share();
      final run = await endpoints.sharedRun.open(
        sessionBuilder,
        receipt.publicId,
      );
      final sent = jsonEncode(
        (run as ProtocolSerialization).toJsonForProtocol(),
      );
      expect(sent, isNot(contains('deleteTokenHash')));
      expect(sent, isNot(contains(receipt.deleteToken)));
    });

    test('an unknown link returns nothing', () async {
      final run = await endpoints.sharedRun.open(
        sessionBuilder,
        const Uuid().v4obj(),
      );
      expect(run, isNull);
    });

    test('only the right token deletes a run', () async {
      final receipt = await share();
      final id = receipt.publicId;
      expect(
        await endpoints.sharedRun.delete(sessionBuilder, id, 'guess'),
        isFalse,
      );
      expect(await endpoints.sharedRun.open(sessionBuilder, id), isNotNull);
      expect(
        await endpoints.sharedRun.delete(
          sessionBuilder,
          id,
          receipt.deleteToken,
        ),
        isTrue,
      );
      expect(await endpoints.sharedRun.open(sessionBuilder, id), isNull);
    });

    test('content that is not a run is refused', () async {
      await expectLater(share(body: 'hello'), throwsA(isA<ShareException>()));
      await expectLater(share(body: '{}'), throwsA(isA<ShareException>()));
      await expectLater(share(met: 9), throwsA(isA<ShareException>()));
    });

    test('content over the size limit is refused', () async {
      final big = jsonEncode({
        'view': {},
        'form': {'code': 'x' * SharedRunEndpoint.maxContentLength},
      });
      await expectLater(share(body: big), throwsA(isA<ShareException>()));
    });

    test('sharing stops at the hourly limit', () async {
      final session = sessionBuilder.build();
      await SharedRun.db.insert(session, [
        for (var i = 0; i < SharedRunEndpoint.maxSharesPerHour; i++)
          SharedRun(
            module: 'm',
            model: 'm',
            requirementsMet: 0,
            requirementsTotal: 0,
            content: content,
            deleteTokenHash: '',
          ),
      ]);
      await expectLater(share(), throwsA(isA<ShareException>()));
    });
  });
}
