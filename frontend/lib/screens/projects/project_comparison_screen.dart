
import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

import '../../models/project_model.dart';
import '../../services/project_service.dart';
import '../fix_input_screen.dart';

class ProjectComparisonScreen extends StatefulWidget {
  final ProjectModel project;

  const ProjectComparisonScreen({
    super.key,
    required this.project,
  });

  @override
  State<ProjectComparisonScreen> createState() =>
      _ProjectComparisonScreenState();
}

class _ProjectComparisonScreenState
    extends State<ProjectComparisonScreen> {
  final ProjectService _service = ProjectService();

  Map<String, dynamic>? _projectDetails;
  Map<String, dynamic>? _result;

  Uint8List? _selectedFileBytes;
  String? _selectedFileName;

  bool _isLoading = true;
  bool _isProcessing = false;
  String? _errorMessage;

  static const int _maxFileSize = 2 * 1024 * 1024;

  bool get _hasBaseline =>
      _projectDetails?['baseline'] != null;

  @override
  void initState() {
    super.initState();
    _loadProject();
  }

  Future<void> _loadProject() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final details =
          await _service.getProject(widget.project.id);

      if (!mounted) return;

      setState(() {
        _projectDetails = details;
        _isLoading = false;
      });
    } catch (error) {
      if (!mounted) return;

      setState(() {
        _errorMessage = error.toString();
        _isLoading = false;
      });
    }
  }

  // Select an OpenAPI JSON or YAML file.
  Future<void> _pickFile() async {
    try {
      final files = await FilePicker.pickFiles(
        type: FileType.custom,
        allowedExtensions: ['json', 'yaml', 'yml'],
      );

      // This version of file_picker returns a List directly.
      if (files.isEmpty) return;

      final picked = files.first;
      final bytes = await picked.readAsBytes();

      final extension = picked.name.contains('.')
          ? picked.name.split('.').last.toLowerCase()
          : '';

      if (!['json', 'yaml', 'yml'].contains(extension)) {
        _showMessage('Please select a JSON or YAML file.');
        return;
      }

      if (bytes.isEmpty) {
        _showMessage('The selected file is empty.');
        return;
      }

      if (bytes.length > _maxFileSize) {
        _showMessage('File size must be 2 MB or less.');
        return;
      }

      if (!mounted) return;

      setState(() {
        _selectedFileBytes = bytes;
        _selectedFileName = picked.name;
        _result = null;
        _errorMessage = null;
      });
    } catch (error) {
      _showMessage('Could not select file: $error');
    }
  }

  // Upload baseline or compare a new specification.
  Future<void> _processFile() async {
    final bytes = _selectedFileBytes;
    final fileName = _selectedFileName;

    if (bytes == null || fileName == null) {
      _showMessage('Please select an API specification file.');
      return;
    }

    if (bytes.isEmpty || bytes.length > _maxFileSize) {
      _showMessage(
        bytes.isEmpty
            ? 'The selected file is empty.'
            : 'File must be 2 MB or smaller.',
      );
      return;
    }

    final hadBaseline = _hasBaseline;

    setState(() {
      _isProcessing = true;
      _errorMessage = null;
      _result = null;
    });

    try {
      final Map<String, dynamic> response;

      if (hadBaseline) {
        // Compare new API with saved baseline.
        response = await _service.compareSpecification(
          projectId: widget.project.id,
          bytes: bytes,
          fileName: fileName,
        );
      } else {
        // First upload the baseline.
        response = await _service.uploadBaseline(
          projectId: widget.project.id,
          bytes: bytes,
          fileName: fileName,
        );
      }

      if (!mounted) return;

      setState(() {
        _result = response;
        _isProcessing = false;
        _selectedFileBytes = null;
        _selectedFileName = null;
      });

      // Refresh project after baseline upload.
      if (!hadBaseline) {
        await _loadProject();
        return;
      }

      // Open Fix Input screen after successful comparison.
      if (response['success'] == true) {
        final report = response['report'];
        final changes =
            report is Map ? report['changes'] : null;

        if (changes is List && changes.isNotEmpty) {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (_) => FixInputScreen(
                project: widget.project,
              ),
            ),
          );
        } else {
          _showMessage(
            'No API changes detected. No fix is required.',
          );
        }
      } else {
        _showMessage(
          response['error']?.toString() ??
              'API comparison was unsuccessful.',
        );
      }
    } catch (error) {
      if (!mounted) return;

      setState(() {
        _errorMessage = error.toString();
        _isProcessing = false;
      });
    }
  }

  void _showMessage(String message) {
    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }

  Widget _buildSummaryCard(
    String title,
    int count,
    Color color,
    IconData icon,
  ) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icon, color: color, size: 30),
            const SizedBox(height: 8),
            Text(
              '$count',
              style: TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.bold,
                color: color,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              title,
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildResults() {
    final report = _result?['report'];

    if (report is! Map) {
      return Card(
        child: ListTile(
          leading: const Icon(
            Icons.check_circle,
            color: Colors.green,
          ),
          title: const Text('Baseline uploaded successfully'),
          subtitle: Text(
            _result?['message']?.toString() ??
                'Your API baseline is saved.',
          ),
        ),
      );
    }

    final changes = report['changes'] is List
        ? List<dynamic>.from(report['changes'] as List)
        : <dynamic>[];

    final breaking =
        (report['breaking_changes'] as num?)?.toInt() ?? 0;

    final potentiallyBreaking =
        (report['potentially_breaking_changes'] as num?)
                ?.toInt() ??
            0;

    final nonBreaking =
        (report['non_breaking_changes'] as num?)?.toInt() ??
            0;

    final impact = _result?['impact_analysis'];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 24),
        Text(
          'Comparison Results',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 12),
        LayoutBuilder(
          builder: (context, constraints) {
            final columns = constraints.maxWidth < 500 ? 1 : 3;

            return GridView.count(
              crossAxisCount: columns,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              childAspectRatio: columns == 1 ? 3.0 : 1.15,
              children: [
                _buildSummaryCard(
                  'Breaking',
                  breaking,
                  Colors.red,
                  Icons.warning_rounded,
                ),
                _buildSummaryCard(
                  'Potentially Breaking',
                  potentiallyBreaking,
                  Colors.orange,
                  Icons.error_outline,
                ),
                _buildSummaryCard(
                  'Non-Breaking',
                  nonBreaking,
                  Colors.green,
                  Icons.check_circle_outline,
                ),
              ],
            );
          },
        ),
        const SizedBox(height: 16),
        Text(
          'All Changes (${report['total_changes'] ?? changes.length})',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: 8),
        if (changes.isEmpty)
          const Card(
            child: ListTile(
              leading: Icon(
                Icons.check_circle,
                color: Colors.green,
              ),
              title: Text('No changes detected'),
            ),
          ),
        ...changes.map((item) {
          if (item is! Map) {
            return const SizedBox.shrink();
          }

          final severity =
              item['severity']?.toString() ?? 'unknown';

          final color = severity == 'breaking'
              ? Colors.red
              : severity == 'potentially_breaking'
                  ? Colors.orange
                  : Colors.green;

          final method = item['method']?.toString();
          final path = item['path']?.toString() ?? '';

          return Card(
            margin: const EdgeInsets.only(bottom: 8),
            child: ListTile(
              leading: Icon(
                Icons.circle,
                color: color,
                size: 14,
              ),
              title: Text(
                item['message']?.toString() ?? 'Change detected',
              ),
              subtitle: Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(
                  [
                    if (method != null && method.isNotEmpty)
                      method,
                    path,
                    severity.replaceAll('_', ' ').toUpperCase(),
                  ].join(' • '),
                ),
              ),
              isThreeLine: true,
            ),
          );
        }),
        if (impact is Map) ...[
          const SizedBox(height: 16),
          Text(
            'Frontend Impact Analysis',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.code),
              title: Text(
                impact['status']?.toString() ?? 'Impact analysis',
              ),
              subtitle: Text(
                impact['message']?.toString() ??
                    'See backend impact-analysis details.',
              ),
            ),
          ),
        ],
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final baseline = _projectDetails?['baseline'];

    return Scaffold(
      appBar: AppBar(
        title: const Text('API Comparison'),
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _errorMessage != null && _projectDetails == null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(
                          Icons.error_outline,
                          size: 44,
                        ),
                        const SizedBox(height: 12),
                        Text(
                          _errorMessage!,
                          textAlign: TextAlign.center,
                        ),
                        const SizedBox(height: 12),
                        ElevatedButton.icon(
                          onPressed: _loadProject,
                          icon: const Icon(Icons.refresh),
                          label: const Text('Retry'),
                        ),
                      ],
                    ),
                  ),
                )
              : SingleChildScrollView(
                  padding: const EdgeInsets.all(20),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        widget.project.name,
                        style: Theme.of(context)
                            .textTheme
                            .headlineSmall,
                      ),
                      const SizedBox(height: 8),
                      Card(
                        child: ListTile(
                          leading: Icon(
                            _hasBaseline
                                ? Icons.check_circle
                                : Icons.upload_file,
                            color: _hasBaseline
                                ? Colors.green
                                : Colors.blue,
                          ),
                          title: Text(
                            _hasBaseline
                                ? 'Baseline Available'
                                : 'Baseline Required',
                          ),
                          subtitle: Text(
                            _hasBaseline
                                ? 'Version: ${baseline is Map ? baseline['version'] ?? 'Unknown' : 'Available'}'
                                : 'Upload an OpenAPI JSON or YAML file to begin.',
                          ),
                        ),
                      ),
                      const SizedBox(height: 20),
                      Text(
                        _hasBaseline
                            ? 'Compare New Specification'
                            : 'Upload Baseline Specification',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      const SizedBox(height: 8),
                      const Text(
                        'Supported formats: .json, .yaml, .yml • Maximum size: 2 MB',
                      ),
                      const SizedBox(height: 16),
                      OutlinedButton.icon(
                        onPressed:
                            _isProcessing ? null : _pickFile,
                        icon: const Icon(Icons.attach_file),
                        label: const Text('Choose API Specification'),
                      ),
                      if (_selectedFileName != null) ...[
                        const SizedBox(height: 12),
                        Card(
                          child: ListTile(
                            leading: const Icon(
                              Icons.description,
                              color: Colors.blue,
                            ),
                            title: Text(_selectedFileName!),
                            subtitle: Text(
                              '${(_selectedFileBytes!.length / 1024).toStringAsFixed(1)} KB',
                            ),
                            trailing: IconButton(
                              tooltip: 'Remove file',
                              onPressed: _isProcessing
                                  ? null
                                  : () {
                                      setState(() {
                                        _selectedFileBytes = null;
                                        _selectedFileName = null;
                                      });
                                    },
                              icon: const Icon(Icons.close),
                            ),
                          ),
                        ),
                      ],
                      const SizedBox(height: 16),
                      SizedBox(
                        width: double.infinity,
                        child: ElevatedButton.icon(
                          onPressed: _isProcessing ||
                                  _selectedFileBytes == null
                              ? null
                              : _processFile,
                          icon: _isProcessing
                              ? const SizedBox(
                                  width: 18,
                                  height: 18,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                  ),
                                )
                              : Icon(
                                  _hasBaseline
                                      ? Icons.compare_arrows
                                      : Icons.cloud_upload,
                                ),
                          label: Text(
                            _isProcessing
                                ? 'Please wait...'
                                : _hasBaseline
                                    ? 'Compare API'
                                    : 'Upload Baseline',
                          ),
                        ),
                      ),
                      if (_errorMessage != null) ...[
                        const SizedBox(height: 16),
                        Card(
                          color: Theme.of(context)
                              .colorScheme
                              .errorContainer,
                          child: Padding(
                            padding: const EdgeInsets.all(12),
                            child: Column(
                              crossAxisAlignment:
                                  CrossAxisAlignment.start,
                              children: [
                                Text(_errorMessage!),
                                Align(
                                  alignment: Alignment.centerRight,
                                  child: TextButton.icon(
                                    onPressed: _processFile,
                                    icon: const Icon(Icons.refresh),
                                    label: const Text('Retry'),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ],
                      if (_result != null) _buildResults(),
                    ],
                  ),
                ),
    );
  }
}
