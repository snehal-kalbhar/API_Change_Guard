
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'theme.dart';
import '../providers/project_provider.dart';
import '../screens/dashboard/dashboard_screen.dart';

class ApiChangeGuardApp extends StatelessWidget {
  const ApiChangeGuardApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (_) => ProjectProvider()..loadProjects(),
        ),
      ],
      child: MaterialApp(
        title: 'API Change Guard',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.darkTheme,
        home: const DashboardScreen(),
      ),
    );
  }
}
