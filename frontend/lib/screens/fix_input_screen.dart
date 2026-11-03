
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/project_model.dart';
import '../providers/project_provider.dart';
import 'fix_preview_screen.dart';

class FixInputScreen extends StatefulWidget {
  final ProjectModel project;

  const FixInputScreen({
    super.key,
    required this.project,
  });

  @override
  State<FixInputScreen> createState() => _FixInputScreenState();
}

class _FixInputScreenState extends State<FixInputScreen> {
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();

    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadFixPreviewData();
    });
  }

  Future<void> _loadFixPreviewData() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final provider = context.read<ProjectProvider>();

      final data = await provider.getFixPreviewData(
        widget.project.id,
      );

      if (!mounted) return;

      final projectId = data['project_id']?.toString() ?? '';
      final projectName = data['project_name']?.toString() ?? '';
      final filePath = data['file_path']?.toString() ?? '';
      final originalCode = data['original_code']?.toString() ?? '';
      final dynamic apiChangeData = data['api_change'];

      if (data['success'] != true ||
          projectId.isEmpty ||
          filePath.isEmpty ||
          originalCode.isEmpty ||
          apiChangeData is! Map ||
          apiChangeData['changes'] is! List ||
          (apiChangeData['changes'] as List).isEmpty) {
        throw Exception('Incomplete Fix Preview data received.');
      }

      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (_) => FixPreviewScreen(
            projectId: projectId,
            projectName: projectName.isEmpty
                ? widget.project.name
                : projectName,
            filePath: filePath,
            originalCode: originalCode,
            apiChange: Map<String, dynamic>.from(apiChangeData),
          ),
        ),
      );
    } catch (error) {
      if (!mounted) return;

      setState(() {
        _isLoading = false;
        _errorMessage = error.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Fix Preview • ${widget.project.name}'),
      ),
      body: SafeArea(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: _isLoading
                ? const Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      CircularProgressIndicator(),
                      SizedBox(height: 20),
                      Text(
                        'Loading Fix Preview data...',
                        style: TextStyle(fontSize: 16),
                      ),
                      SizedBox(height: 8),
                      Text(
                        'Fetching source code and API changes.',
                        textAlign: TextAlign.center,
                      ),
                    ],
                  )
                : Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(
                        Icons.error_outline,
                        color: Colors.red,
                        size: 48,
                      ),
                      const SizedBox(height: 16),
                      const Text(
                        'Unable to Load Fix Preview',
                        style: TextStyle(
                          fontSize: 20,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 12),
                      Text(
                        _errorMessage ?? 'Something went wrong.',
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 24),
                      FilledButton.icon(
                        onPressed: _loadFixPreviewData,
                        icon: const Icon(Icons.refresh),
                        label: const Text('Retry'),
                      ),
                    ],
                  ),
          ),
        ),
      ),
    );
  }
}
