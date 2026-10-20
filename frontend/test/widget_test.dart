
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/app/app.dart';

void main() {
<<<<<<< HEAD
  testWidgets('Dashboard displays API Change Guard content',
      (WidgetTester tester) async {
    await tester.pumpWidget(const ApiChangeGuardApp());

    expect(find.text('Security Dashboard'), findsOneWidget);
    expect(find.text('Welcome to API Change Guard'), findsOneWidget);
    expect(find.text('Overview'), findsOneWidget);
    expect(find.text('Backend Status'), findsOneWidget);

    // Allow the asynchronous backend health check to finish.
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
=======
  testWidgets('API Change Guard dashboard renders', (
    WidgetTester tester,
  ) async {
    // Use a desktop-sized screen for the dashboard test.
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1;

    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const ApiChangeGuardApp());
    await tester.pump();

    // Verify that the app and its dashboard render.
    expect(find.byType(MaterialApp), findsOneWidget);
    expect(find.byType(Scaffold), findsOneWidget);
>>>>>>> origin/main
  });
}
