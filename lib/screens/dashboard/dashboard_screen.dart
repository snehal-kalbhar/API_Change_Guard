import 'package:flutter/material.dart';

import '../../services/project_service.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  bool backendConnected = false;
  bool checkingBackend = true;

  @override
  void initState() {
    super.initState();
    _checkBackend();
  }

  Future<void> _checkBackend() async {
    try {
      await ProjectService().healthCheck();

      if (!mounted) return;

      setState(() {
        backendConnected = true;
        checkingBackend = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        backendConnected = false;
        checkingBackend = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Row(
        children: [
          _buildSidebar(),

          Expanded(
            child: Padding(
              padding: const EdgeInsets.all(32),
              child: _buildDashboard(),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSidebar() {
    return Container(
      width: 240,
      padding: const EdgeInsets.all(20),
      color: const Color(0xFF171A22),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'API Change Guard',
            style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
          ),

          const SizedBox(height: 40),

          _navItem(Icons.dashboard_outlined, 'Dashboard'),

          _navItem(Icons.folder_outlined, 'Projects'),

          _navItem(Icons.history, 'History'),
        ],
      ),
    );
  }

  Widget _navItem(IconData icon, String title) {
    return ListTile(leading: Icon(icon), title: Text(title), onTap: () {});
  }

  Widget _buildDashboard() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Dashboard',
          style: TextStyle(fontSize: 32, fontWeight: FontWeight.bold),
        ),

        const SizedBox(height: 8),

        const Text(
          'Monitor API changes and frontend impact.',
          style: TextStyle(color: Colors.grey, fontSize: 16),
        ),

        const SizedBox(height: 30),

        _buildBackendStatus(),

        const SizedBox(height: 30),

        Row(
          children: [
            _statCard('Projects', '0', Icons.folder_outlined),

            const SizedBox(width: 20),

            _statCard('API Changes', '0', Icons.change_circle_outlined),

            const SizedBox(width: 20),

            _statCard('Critical Issues', '0', Icons.warning_amber_outlined),
          ],
        ),
      ],
    );
  }

  Widget _buildBackendStatus() {
    if (checkingBackend) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(20),
          child: Row(
            children: [
              SizedBox(
                width: 20,
                height: 20,
                child: CircularProgressIndicator(),
              ),
              SizedBox(width: 16),
              Text('Checking backend connection...'),
            ],
          ),
        ),
      );
    }

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Row(
          children: [
            Icon(backendConnected ? Icons.check_circle : Icons.error),

            const SizedBox(width: 12),

            Text(
              backendConnected ? 'Backend Connected' : 'Backend Disconnected',
              style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
            ),
          ],
        ),
      ),
    );
  }

  Widget _statCard(String title, String value, IconData icon) {
    return Expanded(
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Row(
            children: [
              Icon(icon, size: 32),

              const SizedBox(width: 16),

              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(color: Colors.grey)),

                  const SizedBox(height: 8),

                  Text(
                    value,
                    style: const TextStyle(
                      fontSize: 28,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
