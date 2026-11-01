import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'theme.dart';
import '../providers/project_provider.dart';
import '../screens/dashboard/dashboard_screen.dart';

class ApiChangeGuardApp extends StatelessWidget {
  final Future<bool> Function()? ensureBackendRunning;

  const ApiChangeGuardApp({super.key, this.ensureBackendRunning});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => ProjectProvider(),
      child: MaterialApp(
        title: 'API Change Guard',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.darkTheme,
        home: DashboardScreen(ensureBackendRunning: ensureBackendRunning),
      ),
    );
  }
}
