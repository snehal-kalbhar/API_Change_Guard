
import 'package:flutter/material.dart';
import '../../services/project_service.dart';

class DashboardDetailsScreen extends StatefulWidget {
  final String screenType;

  const DashboardDetailsScreen({
    super.key,
    required this.screenType,
  });

  @override
  State<DashboardDetailsScreen> createState() =>
      _DashboardDetailsScreenState();
}

class _DashboardDetailsScreenState
    extends State<DashboardDetailsScreen> {
  final ProjectService _service = ProjectService();

  List<Map<String, dynamic>> projects = [];
  bool isLoading = true;
  String? errorMessage;

  static const bg = Color(0xFF0B1020);
  static const surface = Color(0xFF151E32);
  static const muted = Color(0xFF94A3B8);
  static const borderColor = Color(0xFF293248);

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    try {
      final result = await _service.getProjects();

      if (!mounted) return;

      setState(() {
        projects = result;
        isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        errorMessage = e.toString();
        isLoading = false;
      });
    }
  }

  String get screenTitle {
    switch (widget.screenType) {
      case 'projects':
        return 'Total Projects';
      case 'api_changes':
        return 'API Changes Detected';
      case 'breaking':
        return 'Breaking Changes';
      case 'critical':
        return 'Critical Issues';
      default:
        return 'Dashboard Details';
    }
  }

  List<Map<String, dynamic>> get allChanges {
    final List<Map<String, dynamic>> changes = [];

    for (final project in projects) {
      final comparisons =
          project['comparisons'] as List<dynamic>? ?? [];

      for (final comparison in comparisons) {
        final report =
            comparison['change_report'] as Map<String, dynamic>?;

        final items = report?['changes'] as List<dynamic>? ?? [];

        for (final item in items) {
          if (item is Map) {
            changes.add({
              ...Map<String, dynamic>.from(item),
              'project_name': project['name'] ?? 'Unknown Project',
              'created_at': comparison['created_at'] ?? '',
            });
          }
        }
      }
    }

    return changes;
  }

  List<Map<String, dynamic>> get displayedChanges {
    if (widget.screenType == 'breaking') {
      return allChanges
          .where((change) => change['severity'] == 'breaking')
          .toList();
    }

    if (widget.screenType == 'api_changes') {
      return allChanges;
    }

    return [];
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: bg,
      appBar: AppBar(
        backgroundColor: surface,
        foregroundColor: Colors.white,
        title: Text(screenTitle),
      ),
      body: isLoading
          ? const Center(
              child: CircularProgressIndicator(),
            )
          : errorMessage != null
              ? _buildError()
              : _buildContent(),
    );
  }

  Widget _buildContent() {
    if (widget.screenType == 'projects') {
      return _buildProjects();
    }

    if (widget.screenType == 'critical') {
      return _buildEmpty(
        Icons.error_outline,
        'Critical Issues data is not available yet.',
        'The backend currently returns null for critical issues.',
      );
    }

    final changes = displayedChanges;

    if (changes.isEmpty) {
      return _buildEmpty(
        Icons.check_circle_outline,
        'No changes found',
        'There are no records available in this category.',
      );
    }

    return ListView.builder(
      padding: const EdgeInsets.all(20),
      itemCount: changes.length,
      itemBuilder: (context, index) {
        return _buildChangeCard(changes[index]);
      },
    );
  }

  Widget _buildProjects() {
    if (projects.isEmpty) {
      return _buildEmpty(
        Icons.folder_open,
        'No projects found',
        'Your registered projects will appear here.',
      );
    }

    return ListView.builder(
      padding: const EdgeInsets.all(20),
      itemCount: projects.length,
      itemBuilder: (context, index) {
        final project = projects[index];

        return Container(
          margin: const EdgeInsets.only(bottom: 14),
          padding: const EdgeInsets.all(18),
          decoration: _decoration(),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                project['name']?.toString() ?? 'Unnamed Project',
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 17,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 10),
              _detail('Description',
                  project['description']?.toString() ?? 'N/A'),
              _detail('Repository',
                  project['repository_url']?.toString() ?? 'N/A'),
              _detail(
                'Comparisons',
                '${(project['comparisons'] as List?)?.length ?? 0}',
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildChangeCard(Map<String, dynamic> change) {
    final severity = change['severity']?.toString() ?? 'unknown';

    final color = severity == 'breaking'
        ? const Color(0xFFF87171)
        : severity == 'potentially_breaking'
            ? const Color(0xFFFBBF24)
            : const Color(0xFF38BDF8);

    final method = change['method']?.toString();
    final path = change['path']?.toString() ?? 'Unknown endpoint';

    return Container(
      margin: const EdgeInsets.only(bottom: 14),
      padding: const EdgeInsets.all(18),
      decoration: _decoration(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  change['type']?.toString() ?? 'API Change',
                  style: const TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                    fontSize: 16,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 5,
                ),
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Text(
                  severity.toUpperCase(),
                  style: TextStyle(
                    color: color,
                    fontSize: 10,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _detail('Project', change['project_name']?.toString() ?? 'N/A'),
          _detail(
            'Endpoint',
            method == null ? path : '$method $path',
          ),
          _detail('Details', change['message']?.toString() ?? 'N/A'),
        ],
      ),
    );
  }

  Widget _detail(String label, String value) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: const TextStyle(
              color: muted,
              fontSize: 11,
            ),
          ),
          const SizedBox(height: 3),
          Text(
            value,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 13,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildEmpty(
    IconData icon,
    String title,
    String subtitle,
  ) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(25),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, color: muted, size: 45),
            const SizedBox(height: 15),
            Text(
              title,
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              subtitle,
              textAlign: TextAlign.center,
              style: const TextStyle(color: muted),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildError() {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.cloud_off, color: Colors.red, size: 40),
          const SizedBox(height: 12),
          const Text(
            'Unable to load data',
            style: TextStyle(color: Colors.white),
          ),
          const SizedBox(height: 12),
          ElevatedButton(
            onPressed: () {
              setState(() {
                isLoading = true;
                errorMessage = null;
              });
              _loadData();
            },
            child: const Text('Retry'),
          ),
        ],
      ),
    );
  }

  BoxDecoration _decoration() {
    return BoxDecoration(
      color: surface,
      borderRadius: BorderRadius.circular(15),
      border: Border.all(color: borderColor),
    );
  }
}
