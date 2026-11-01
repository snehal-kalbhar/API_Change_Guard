import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:frontend/app/app.dart';

void main() {
  testWidgets('Dashboard displays API Change Guard content', (
    WidgetTester tester,
  ) async {
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1;

    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    var backendStartupCalls = 0;

    final mockClient = MockClient((request) async {
      if (request.url.path == '/api/health') {
        return http.Response(
          jsonEncode({'success': true, 'status': 'running'}),
          200,
          headers: {'content-type': 'application/json'},
        );
      }

      if (request.url.path == '/api/projects') {
        return http.Response(
          jsonEncode({'success': true, 'count': 0, 'projects': <dynamic>[]}),
          200,
          headers: {'content-type': 'application/json'},
        );
      }

      return http.Response(
        jsonEncode({'success': false, 'error': 'Unexpected test request'}),
        404,
        headers: {'content-type': 'application/json'},
      );
    });

    await http.runWithClient(() async {
      await tester.pumpWidget(
        ApiChangeGuardApp(
          ensureBackendRunning: () async {
            backendStartupCalls++;
            return true;
          },
        ),
      );

      expect(find.text('Security Dashboard'), findsOneWidget);
      expect(find.text('Welcome to API Change Guard'), findsOneWidget);
      expect(find.text('Overview'), findsOneWidget);
      expect(find.text('Backend Status'), findsOneWidget);

      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(backendStartupCalls, 1);
    }, () => mockClient);
  });
}
