
import 'package:flutter/material.dart';

import '../../services/project_service.dart';
import '../projects/projects_screen.dart';
import 'dashboard_details_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  bool backendConnected = false;
  bool checkingBackend = true;
  bool loadingStats = true;

  String selectedPage = 'Dashboard';

  int totalProjects = 0;
  int apiChangesDetected = 0;
  int breakingChanges = 0;
  int? criticalIssues;

  List<Map<String, dynamic>> recentActivity = [];

  static const bg = Color(0xFF0B1020);
  static const sidebar = Color(0xFF101729);
  static const surface = Color(0xFF151E32);
  static const purple = Color(0xFF8B5CF6);
  static const muted = Color(0xFF94A3B8);
  static const borderColor = Color(0xFF293248);

  @override
  void initState() {
    super.initState();
    _checkBackend();
    _loadDashboardSummary();
  }

  Future<void> _checkBackend() async {
    try {
      await ProjectService().healthCheck();

      if (!mounted) return;

      setState(() {
        backendConnected = true;
        checkingBackend = false;
      });
    } catch (_) {
      if (!mounted) return;

      setState(() {
        backendConnected = false;
        checkingBackend = false;
      });
    }
  }

  Future<void> _loadDashboardSummary() async {
    setState(() {
      loadingStats = true;
    });

    try {
      final result =
          await ProjectService().getDashboardSummary();

      if (!mounted) return;

      final activityData =
          result['recent_activity'] as List<dynamic>? ?? [];

      setState(() {
        totalProjects =
            (result['total_projects'] as num?)?.toInt() ?? 0;

        apiChangesDetected =
            (result['api_changes_detected'] as num?)?.toInt() ?? 0;

        breakingChanges =
            (result['breaking_changes'] as num?)?.toInt() ?? 0;

        criticalIssues =
            (result['critical_issues'] as num?)?.toInt();

        recentActivity = activityData
            .map((item) => Map<String, dynamic>.from(item))
            .toList();

        loadingStats = false;
      });
    } catch (error) {
      if (!mounted) return;

      setState(() {
        loadingStats = false;
      });

      debugPrint('Dashboard summary error: $error');
    }
  }

  void _openDetailsScreen(String screenType) {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => DashboardDetailsScreen(
          screenType: screenType,
        ),
      ),
    ).then((_) {
      if (mounted) {
        _loadDashboardSummary();
      }
    });
  }

  void _selectPage(String page) {
    if (page == 'Projects') {
      setState(() => selectedPage = page);

      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (context) => const ProjectsScreen(),
        ),
      ).then((_) {
        if (mounted) {
          setState(() => selectedPage = 'Dashboard');
          _loadDashboardSummary();
        }
      });

      return;
    }

    if (page == 'API Changes') {
      setState(() => selectedPage = page);
      _openDetailsScreen('api_changes');
      return;
    }

    if (page == 'History') {
      setState(() => selectedPage = page);
      _openDetailsScreen('history');
      return;
    }

    setState(() => selectedPage = page);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: bg,
      body: Row(
        children: [
          _buildSidebar(),
          Expanded(
            child: SafeArea(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(30),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _buildHeader(),
                    const SizedBox(height: 30),
                    _buildWelcome(),
                    const SizedBox(height: 28),
                    const Text(
                      'Overview',
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 22,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 18),
                    _buildStats(),
                    const SizedBox(height: 28),
                    _buildBackendCard(),
                    const SizedBox(height: 28),
                    _buildQuickActions(),
                    const SizedBox(height: 28),
                    _buildActivity(),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSidebar() {
    return Container(
      width: 235,
      color: sidebar,
      padding: const EdgeInsets.symmetric(
        horizontal: 16,
        vertical: 28,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: purple.withValues(alpha: 0.18),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: const Icon(
                  Icons.shield_outlined,
                  color: purple,
                  size: 27,
                ),
              ),
              const SizedBox(width: 10),
              const Expanded(
                child: Text(
                  'API Change\nGuard',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 17,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 42),
          const Padding(
            padding: EdgeInsets.only(left: 12, bottom: 12),
            child: Text(
              'WORKSPACE',
              style: TextStyle(
                color: muted,
                fontSize: 11,
                letterSpacing: 1.5,
              ),
            ),
          ),
          _navItem(Icons.dashboard_outlined, 'Dashboard'),
          _navItem(Icons.folder_outlined, 'Projects'),
          _navItem(Icons.compare_arrows, 'API Changes'),
          _navItem(Icons.history, 'History'),
          const Spacer(),
          const Divider(color: borderColor),
          _navItem(Icons.settings_outlined, 'Settings'),
          const SizedBox(height: 10),
          const Text(
            'SECURE YOUR APIs',
            style: TextStyle(color: muted, fontSize: 10),
          ),
        ],
      ),
    );
  }

  Widget _navItem(IconData icon, String title) {
    final selected = selectedPage == title;

    return Padding(
      padding: const EdgeInsets.only(bottom: 7),
      child: InkWell(
        borderRadius: BorderRadius.circular(10),
        onTap: () => _selectPage(title),
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(
            horizontal: 12,
            vertical: 13,
          ),
          decoration: BoxDecoration(
            color: selected
                ? purple.withValues(alpha: 0.18)
                : Colors.transparent,
            borderRadius: BorderRadius.circular(10),
          ),
          child: Row(
            children: [
              Icon(
                icon,
                size: 20,
                color: selected ? purple : muted,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    color: selected ? Colors.white : muted,
                    fontWeight: selected
                        ? FontWeight.w600
                        : FontWeight.normal,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildHeader() {
    return LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 650;

        final heading = const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Security Dashboard',
              style: TextStyle(
                color: Colors.white,
                fontSize: 27,
                fontWeight: FontWeight.bold,
              ),
            ),
            SizedBox(height: 6),
            Text(
              'Monitor your APIs and detect breaking changes.',
              style: TextStyle(color: muted, fontSize: 14),
            ),
          ],
        );

        final notifications = Container(
          padding: const EdgeInsets.symmetric(
            horizontal: 13,
            vertical: 10,
          ),
          decoration: BoxDecoration(
            color: surface,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: borderColor),
          ),
          child: const Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                Icons.notifications_none,
                color: Colors.white,
                size: 20,
              ),
              SizedBox(width: 8),
              Text(
                'Notifications',
                style: TextStyle(color: Colors.white),
              ),
            ],
          ),
        );

        if (compact) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              heading,
              const SizedBox(height: 16),
              notifications,
            ],
          );
        }

        return Row(
          children: [
            Expanded(child: heading),
            const SizedBox(width: 16),
            notifications,
          ],
        );
      },
    );
  }

  Widget _buildWelcome() {
    return LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 600;

        final message = const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Welcome to API Change Guard',
              style: TextStyle(
                color: Colors.white,
                fontSize: 23,
                fontWeight: FontWeight.bold,
              ),
            ),
            SizedBox(height: 10),
            Text(
              'Track API changes, review impact, and keep your integrations safe.',
              style: TextStyle(
                color: Color(0xFFD1D5F0),
                fontSize: 14,
              ),
            ),
          ],
        );

        return Container(
          width: double.infinity,
          padding: const EdgeInsets.all(27),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(18),
            gradient: const LinearGradient(
              colors: [
                Color(0xFF29215A),
                Color(0xFF172B49),
              ],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
          ),
          child: compact
              ? message
              : Row(
                  children: [
                    Expanded(child: message),
                    const SizedBox(width: 20),
                    const Icon(
                      Icons.security,
                      color: Color(0xFFB9A5FF),
                      size: 65,
                    ),
                  ],
                ),
        );
      },
    );
  }

  Widget _buildStats() {
    return LayoutBuilder(
      builder: (context, constraints) {
        final count = constraints.maxWidth < 650 ? 2 : 4;
        const spacing = 14.0;

        final cardWidth =
            (constraints.maxWidth - (count - 1) * spacing) / count;

        final cards = [
          _statCard(
            'Total Projects',
            loadingStats ? '...' : '$totalProjects',
            Icons.folder_open,
            purple,
            'projects',
          ),
          _statCard(
            'API Changes Detected',
            loadingStats ? '...' : '$apiChangesDetected',
            Icons.sync_alt,
            const Color(0xFF38BDF8),
            'api_changes',
          ),
          _statCard(
            'Breaking Changes',
            loadingStats ? '...' : '$breakingChanges',
            Icons.warning_amber,
            const Color(0xFFFBBF24),
            'breaking',
          ),
          _statCard(
            'Critical Issues',
            loadingStats
                ? '...'
                : (criticalIssues?.toString() ?? 'N/A'),
            Icons.error_outline,
            const Color(0xFFF87171),
            'critical',
          ),
        ];

        return Wrap(
          spacing: spacing,
          runSpacing: spacing,
          children: cards
              .map(
                (card) => SizedBox(
                  width: cardWidth,
                  child: card,
                ),
              )
              .toList(),
        );
      },
    );
  }

  Widget _statCard(
    String title,
    String value,
    IconData icon,
    Color accent,
    String screenType,
  ) {
    return Material(
      color: surface,
      borderRadius: BorderRadius.circular(15),
      child: InkWell(
        borderRadius: BorderRadius.circular(15),
        onTap: loadingStats
            ? null
            : () => _openDetailsScreen(screenType),
        child: Container(
          constraints: const BoxConstraints(minHeight: 155),
          padding: const EdgeInsets.all(18),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(15),
            border: Border.all(color: borderColor),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(icon, color: accent, size: 25),
              const SizedBox(height: 16),
              Text(
                value,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 23,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                title,
                maxLines: 2,
                softWrap: true,
                overflow: TextOverflow.visible,
                style: const TextStyle(
                  color: muted,
                  fontSize: 12,
                  height: 1.4,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildBackendCard() {
    final statusColor = checkingBackend
        ? const Color(0xFFFBBF24)
        : backendConnected
            ? const Color(0xFF34D399)
            : const Color(0xFFF87171);

    final statusText = checkingBackend
        ? 'Checking connection...'
        : backendConnected
            ? 'Backend Connected'
            : 'Backend Disconnected';

    final statusIcon = Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: statusColor.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(12),
      ),
      child: checkingBackend
          ? SizedBox(
              width: 24,
              height: 24,
              child: CircularProgressIndicator(
                strokeWidth: 2,
                color: statusColor,
              ),
            )
          : Icon(
              backendConnected
                  ? Icons.check_circle_outline
                  : Icons.cloud_off,
              color: statusColor,
              size: 25,
            ),
    );

    final details = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Backend Status',
          style: TextStyle(
            color: Colors.white,
            fontWeight: FontWeight.bold,
            fontSize: 16,
          ),
        ),
        const SizedBox(height: 6),
        Text(
          statusText,
          style: TextStyle(color: statusColor),
        ),
      ],
    );

    final retryButton = OutlinedButton.icon(
      onPressed: checkingBackend
          ? null
          : () {
              setState(() => checkingBackend = true);
              _checkBackend();
            },
      icon: const Icon(Icons.refresh, size: 18),
      label: const Text('Check again'),
    );

    return Container(
      padding: const EdgeInsets.all(22),
      decoration: BoxDecoration(
        color: surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: borderColor),
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          if (constraints.maxWidth < 430) {
            return Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    statusIcon,
                    const SizedBox(width: 16),
                    Expanded(child: details),
                  ],
                ),
                const SizedBox(height: 14),
                retryButton,
              ],
            );
          }

          return Row(
            children: [
              statusIcon,
              const SizedBox(width: 16),
              Expanded(child: details),
              const SizedBox(width: 8),
              retryButton,
            ],
          );
        },
      ),
    );
  }

  Widget _buildQuickActions() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Quick Actions',
          style: TextStyle(
            color: Colors.white,
            fontSize: 21,
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 16),
        LayoutBuilder(
          builder: (context, constraints) {
            final count = constraints.maxWidth < 600 ? 1 : 3;
            final width =
                (constraints.maxWidth - (count - 1) * 14) / count;

            return Wrap(
              spacing: 14,
              runSpacing: 14,
              children: [
                SizedBox(
                  width: width,
                  child: _actionCard(
                    Icons.add_circle_outline,
                    'Add Project',
                    'Connect a project to monitor',
                    purple,
                    () => _selectPage('Projects'),
                  ),
                ),
                SizedBox(
                  width: width,
                  child: _actionCard(
                    Icons.compare_arrows,
                    'Review Changes',
                    'Inspect API differences',
                    const Color(0xFF38BDF8),
                    () => _selectPage('API Changes'),
                  ),
                ),
                SizedBox(
                  width: width,
                  child: _actionCard(
                    Icons.history,
                    'View History',
                    'See previous activity',
                    const Color(0xFF34D399),
                    () => _selectPage('History'),
                  ),
                ),
              ],
            );
          },
        ),
      ],
    );
  }

  Widget _actionCard(
    IconData icon,
    String title,
    String subtitle,
    Color accent,
    VoidCallback onTap,
  ) {
    return Material(
      color: surface,
      borderRadius: BorderRadius.circular(15),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(15),
        child: Container(
          padding: const EdgeInsets.all(19),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(15),
            border: Border.all(color: borderColor),
          ),
          child: Row(
            children: [
              Icon(icon, color: accent, size: 27),
              const SizedBox(width: 13),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: const TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      subtitle,
                      style: const TextStyle(
                        color: muted,
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
              ),
              const Icon(
                Icons.arrow_forward_ios,
                color: muted,
                size: 14,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildActivity() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(23),
      decoration: BoxDecoration(
        color: surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: borderColor),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Recent Activity',
            style: TextStyle(
              color: Colors.white,
              fontSize: 20,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 20),

          if (loadingStats)
            const Center(
              child: CircularProgressIndicator(),
            )
          else if (recentActivity.isEmpty)
            const Center(
              child: Column(
                children: [
                  Icon(
                    Icons.history,
                    color: muted,
                    size: 38,
                  ),
                  SizedBox(height: 10),
                  Text(
                    'No recent activity yet',
                    style: TextStyle(color: muted),
                  ),
                  SizedBox(height: 5),
                  Text(
                    'Your API monitoring activity will appear here.',
                    style: TextStyle(
                      color: muted,
                      fontSize: 12,
                    ),
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            )
          else
            ...recentActivity.map((activity) {
              final dateValue =
                  activity['created_at']?.toString() ?? '';

              final date = DateTime.tryParse(dateValue);

              final formattedDate = date == null
                  ? 'Date unavailable'
                  : '${date.day}/${date.month}/${date.year}';

              final totalChanges =
                  activity['total_changes'] ?? 0;

              final breaking =
                  activity['breaking_changes'] ?? 0;

              final projectName =
                  activity['project_name'] ??
                  activity['project'] ??
                  'API Comparison';

              return Padding(
                padding: const EdgeInsets.only(bottom: 16),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(
                      Icons.check_circle_outline,
                      color: Color(0xFF34D399),
                      size: 23,
                    ),
                    const SizedBox(width: 13),
                    Expanded(
                      child: Column(
                        crossAxisAlignment:
                            CrossAxisAlignment.start,
                        children: [
                          Text(
                            projectName.toString(),
                            style: const TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            '$totalChanges changes detected • '
                            '$breaking breaking changes',
                            style: const TextStyle(
                              color: muted,
                              fontSize: 12,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            formattedDate,
                            style: const TextStyle(
                              color: muted,
                              fontSize: 11,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              );
            }),
        ],
      ),
    );
  }
}
