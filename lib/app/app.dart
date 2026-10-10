import 'package:flutter/material.dart';

import 'theme.dart';
import '../screens/dashboard/dashboard_screen.dart';

class ApiChangeGuardApp extends StatelessWidget {
  const ApiChangeGuardApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'API Change Guard',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.darkTheme,
      home: const DashboardScreen(),
    );
  }
}
