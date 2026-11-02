import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

import '../../models/project_model.dart';
import '../../services/project_service.dart';
import '../fix_preview_screen.dart';

class ProjectComparisonScreen extends StatefulWidget {
  final ProjectModel project;

  const ProjectComparisonScreen({super.key, required this.project});

  @override
  State<ProjectComparisonScreen> createState() =>
      _ProjectComparisonScreenState();
}

class _ProjectComparisonScreenState extends State<ProjectComparisonScreen> {
  final ProjectService _service = ProjectService();

  Map<String, dynamic>? _projectDetails;
  Map<String, dynamic>? _result;

  Uint8List? _selectedFileBytes;
  String? _selectedFileName;

  bool _isLoading = true;
  bool _isProcessing = false;
  String? _errorMessage;

  static const int _maxFileSize = 2 * 1024 * 1024;

  bool get _hasBaseline => _projectDetails?['baseline'] != null;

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
      final details = await _service.getProject(widget.project.id);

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

  // Upload the baseline or compare a new specification.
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
        response = await _service.compareSpecification(
          projectId: widget.project.id,
          bytes: bytes,
          fileName: fileName,
        );
      } else {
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

      if (!hadBaseline) {
        await _loadProject();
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

    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(message)));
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
            Text(title, textAlign: TextAlign.center),
          ],
        ),
      ),
    );
  }

  Widget _buildImpactAnalysis(Map impact, Map<String, dynamic> apiChange) {
    final frontend = impact['frontend_analysis'];

    final affectedFiles = frontend is Map && frontend['affected_files'] is List
        ? List<dynamic>.from(frontend['affected_files'] as List)
        : <dynamic>[];

    final filesScanned = frontend is Map
        ? (frontend['files_scanned'] as num?)?.toInt() ?? 0
        : 0;

    final aiStatus = impact['ai_status']?.toString() ?? 'unknown';

    final aiAnalysis =
        impact['ai_analysis']?.toString() ?? 'No AI analysis was returned.';

    final analysisNote = frontend is Map
        ? frontend['analysis_note']?.toString()
        : null;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 16),
        Text(
          'Frontend Impact Analysis',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: 8),

        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.analytics_outlined),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Source analysis: $filesScanned files scanned',
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  '${affectedFiles.length} potentially affected file(s) found.',
                ),
                const SizedBox(height: 8),
                Text(
                  'AI analysis: ${aiStatus.toUpperCase()}',
                  style: TextStyle(
                    fontWeight: FontWeight.w600,
                    color: aiStatus == 'completed'
                        ? Colors.green
                        : aiStatus == 'unavailable'
                        ? Colors.orange
                        : Colors.blueGrey,
                  ),
                ),
                const SizedBox(height: 12),
                SelectableText(aiAnalysis),
              ],
            ),
          ),
        ),

        if (affectedFiles.isNotEmpty) ...[
          const SizedBox(height: 16),
          Text(
            'Potentially Affected Files',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 8),

          ...affectedFiles.map((item) {
            if (item is! Map) {
              return const SizedBox.shrink();
            }

            final filePath = item['file']?.toString() ?? '';

            final matchedChanges = item['matched_changes'] is List
                ? List<dynamic>.from(item['matched_changes'] as List)
                : <dynamic>[];

            final evidence = item['evidence'] is List
                ? List<dynamic>.from(item['evidence'] as List)
                : <dynamic>[];

            return Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: ExpansionTile(
                leading: const Icon(
                  Icons.insert_drive_file_outlined,
                  color: Colors.orange,
                ),
                title: Text(
                  filePath,
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
                subtitle: Text(
                  '${matchedChanges.length} matching change(s) • '
                  '${evidence.length} evidence line(s)',
                ),
                childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                children: [
                  if (matchedChanges.isNotEmpty) ...[
                    const Align(
                      alignment: Alignment.centerLeft,
                      child: Text(
                        'Matched API changes',
                        style: TextStyle(fontWeight: FontWeight.bold),
                      ),
                    ),
                    const SizedBox(height: 6),
                    ...matchedChanges.map((change) {
                      String description;

                      if (change is Map) {
                        description =
                            [
                                  change['type']?.toString(),
                                  change['method']?.toString(),
                                  change['path']?.toString(),
                                  change['message']?.toString(),
                                ]
                                .where(
                                  (value) => value != null && value.isNotEmpty,
                                )
                                .join(' • ');
                      } else {
                        description = change.toString();
                      }

                      return Padding(
                        padding: const EdgeInsets.only(bottom: 6),
                        child: Align(
                          alignment: Alignment.centerLeft,
                          child: Text('• $description'),
                        ),
                      );
                    }),
                  ],

                  if (evidence.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    const Align(
                      alignment: Alignment.centerLeft,
                      child: Text(
                        'Source evidence',
                        style: TextStyle(fontWeight: FontWeight.bold),
                      ),
                    ),
                    const SizedBox(height: 6),
                    ...evidence.map((entry) {
                      if (entry is! Map) {
                        return const SizedBox.shrink();
                      }

                      return Container(
                        width: double.infinity,
                        margin: const EdgeInsets.only(bottom: 6),
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: Theme.of(
                            context,
                          ).colorScheme.surfaceContainerHighest,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: SelectableText(
                          'Line ${entry['line'] ?? '?'}: '
                          '${entry['text'] ?? ''}',
                          style: const TextStyle(
                            fontFamily: 'monospace',
                            fontSize: 12,
                          ),
                        ),
                      );
                    }),
                  ],

                  const SizedBox(height: 8),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      onPressed: filePath.isEmpty
                          ? null
                          : () {
                              Navigator.push(
                                context,
                                MaterialPageRoute(
                                  builder: (_) => FixPreviewScreen(
                                    projectId: widget.project.id,
                                    projectName: widget.project.name,
                                    filePath: filePath,
                                    originalCode: null,
                                    apiChange: apiChange,
                                  ),
                                ),
                              );
                            },
                      icon: const Icon(Icons.auto_fix_high),
                      label: const Text('Generate Fix for This File'),
                    ),
                  ),
                ],
              ),
            );
          }),
        ] else ...[
          const Card(
            child: ListTile(
              leading: Icon(Icons.info_outline),
              title: Text('No candidate files found'),
              subtitle: Text(
                'No supported source files matched the changed API paths. '
                'This does not guarantee that the frontend is unaffected.',
              ),
            ),
          ),
        ],

        if (analysisNote != null && analysisNote.isNotEmpty) ...[
          const SizedBox(height: 8),
          Text(analysisNote, style: Theme.of(context).textTheme.bodySmall),
        ],
      ],
    );
  }

  Widget _buildResults() {
    final report = _result?['report'];

    if (report is! Map) {
      return Card(
        child: ListTile(
          leading: const Icon(Icons.check_circle, color: Colors.green),
          title: const Text('Baseline uploaded successfully'),
          subtitle: Text(
            _result?['message']?.toString() ?? 'Your API baseline is saved.',
          ),
        ),
      );
    }

    final changes = report['changes'] is List
        ? List<dynamic>.from(report['changes'] as List)
        : <dynamic>[];

    final breaking = (report['breaking_changes'] as num?)?.toInt() ?? 0;

    final potentiallyBreaking =
        (report['potentially_breaking_changes'] as num?)?.toInt() ?? 0;

    final nonBreaking = (report['non_breaking_changes'] as num?)?.toInt() ?? 0;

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
              leading: Icon(Icons.check_circle, color: Colors.green),
              title: Text('No changes detected'),
            ),
          ),
        ...changes.map((item) {
          if (item is! Map) {
            return const SizedBox.shrink();
          }

          final severity = item['severity']?.toString() ?? 'unknown';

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
              leading: Icon(Icons.circle, color: color, size: 14),
              title: Text(item['message']?.toString() ?? 'Change detected'),
              subtitle: Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(
                  [
                    if (method != null && method.isNotEmpty) method,
                    path,
                    severity.replaceAll('_', ' ').toUpperCase(),
                  ].join(' • '),
                ),
              ),
              isThreeLine: true,
            ),
          );
        }),
        if (impact is Map)
          _buildImpactAnalysis(impact, Map<String, dynamic>.from(report)),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final baseline = _projectDetails?['baseline'];

    return Scaffold(
      appBar: AppBar(title: const Text('API Comparison')),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _errorMessage != null && _projectDetails == null
          ? Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.error_outline, size: 44),
                    const SizedBox(height: 12),
                    Text(_errorMessage!, textAlign: TextAlign.center),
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
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  const SizedBox(height: 8),
                  Card(
                    child: ListTile(
                      leading: Icon(
                        _hasBaseline ? Icons.check_circle : Icons.upload_file,
                        color: _hasBaseline ? Colors.green : Colors.blue,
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
                    onPressed: _isProcessing ? null : _pickFile,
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
                      onPressed: _isProcessing || _selectedFileBytes == null
                          ? null
                          : _processFile,
                      icon: _isProcessing
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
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
                      color: Theme.of(context).colorScheme.errorContainer,
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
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
