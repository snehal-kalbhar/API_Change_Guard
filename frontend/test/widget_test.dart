import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/app/app.dart';

void main() {
  testWidgets('Dashboard displays API Change Guard content',
      (WidgetTester tester) async {
    // Use a desktop-sized screen for the dashboard test.
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1;

    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const ApiChangeGuardApp());

    expect(find.text('Security Dashboard'), findsOneWidget);
    expect(find.text('Welcome to API Change Guard'), findsOneWidget);
    expect(find.text('Overview'), findsOneWidget);
    expect(find.text('Backend Status'), findsOneWidget);

    // Allow the asynchronous backend health check to finish.
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
  });
}