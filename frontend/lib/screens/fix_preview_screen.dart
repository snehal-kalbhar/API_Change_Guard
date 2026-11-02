import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/project_provider.dart';
import '../utils/download_helper.dart';

class FixPreviewScreen extends StatefulWidget {
  final String projectId;
  final String projectName;
  final String filePath;
  final String? originalCode;
  final Map<String, dynamic> apiChange;

  const FixPreviewScreen({
    super.key,
    required this.projectId,
    required this.projectName,
    required this.filePath,
    this.originalCode,
    required this.apiChange,
  });

  @override
  State<FixPreviewScreen> createState() => _FixPreviewScreenState();
}

class _FixPreviewScreenState extends State<FixPreviewScreen> {
  static const Color background = Color(0xFF0B1020);
  static const Color panel = Color(0xFF151E32);
  static const Color border = Color(0xFF293248);
  static const Color muted = Color(0xFF94A3B8);
  static const Color purple = Color(0xFF8B5CF6);
  static const Color green = Color(0xFF34D399);
  static const Color red = Color(0xFFF87171);
  static const Color amber = Color(0xFFFBBF24);

  bool _loading = false;
  bool _downloading = false;

  String? _error;
  String? _proposedCode;
  String? _verificationExplanation;

  String _verdict = 'NOT RUN';
  bool? _originalCodeModified;
  String? _originalCode;

  @override
  void initState() {
    super.initState();
    _originalCode = widget.originalCode;
  }

  Future<void> _generateFix() async {
    if (widget.projectId.trim().isEmpty) {
      setState(() => _error = 'Project ID is missing.');
      return;
    }

    final hasManualSource =
        widget.originalCode != null && widget.originalCode!.trim().isNotEmpty;

    final hasFilePath = widget.filePath.trim().isNotEmpty;

    if (!hasManualSource && !hasFilePath) {
      setState(() {
        _error = 'Original source code or a valid file path is required.';
      });
      return;
    }

    if (widget.apiChange['changes'] is! List) {
      setState(() {
        _error = 'API change JSON must contain a "changes" list.';
      });
      return;
    }

    setState(() {
      _loading = true;
      _error = null;
      _proposedCode = null;
      _verificationExplanation = null;
      _verdict = 'NOT RUN';
      _originalCodeModified = null;
    });

    try {
      final provider = context.read<ProjectProvider>();

      final result = await provider.generateFix(
        projectId: widget.projectId,
        apiChange: widget.apiChange,
        sourceCode: hasManualSource ? widget.originalCode : null,
        filePath: hasManualSource ? null : widget.filePath,
      );

      if (!mounted) return;

      final verification = result['verification'];

      final verdict = verification is Map
          ? verification['verdict']?.toString().toUpperCase()
          : null;

      final proposed = result['proposed_code'];

      final returnedOriginal = result['original_code'];

      final explanation = verification is Map
          ? verification['explanation']?.toString()
          : null;

      setState(() {
        if (returnedOriginal is String && returnedOriginal.trim().isNotEmpty) {
          _originalCode = returnedOriginal;
        }

        if (result['success'] == true &&
            proposed is String &&
            proposed.trim().isNotEmpty) {
          _proposedCode = proposed;
        } else {
          _error =
              result['error']?.toString() ??
              'The backend did not return a usable proposal.';
        }

        if (verdict == 'VERIFIED' || verdict == 'REJECTED') {
          _verdict = verdict!;
        } else {
          _verdict = 'NOT RUN';
        }

        _verificationExplanation = explanation;

        _originalCodeModified = result['original_code_modified'] is bool
            ? result['original_code_modified'] as bool
            : null;
      });
    } catch (error) {
      if (!mounted) return;

      setState(() {
        _error = 'Unable to generate fix. Check backend connection.\n$error';
        _verdict = 'NOT RUN';
      });
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  Future<void> _downloadFix() async {
    final code = _proposedCode;

    if (code == null || code.trim().isEmpty) {
      _showMessage('Generate a fix before downloading.');
      return;
    }

    final originalName = widget.filePath.split(RegExp(r'[/\\]')).last.trim();

    final safeName = originalName.replaceAll(RegExp(r'[^a-zA-Z0-9._-]'), '_');

    final fileName = safeName.isEmpty ? 'fixed_code.txt' : 'fixed_$safeName';

    setState(() => _downloading = true);

    try {
      final downloaded = await downloadTextFile(fileName, code);

      if (!mounted) return;

      _showMessage(
        downloaded
            ? 'Fixed code download started.'
            : 'Download is not supported on this platform.',
      );
    } catch (error) {
      if (!mounted) return;

      _showMessage('Download failed: $error');
    } finally {
      if (mounted) {
        setState(() => _downloading = false);
      }
    }
  }

  void _showMessage(String message) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  Color get _verdictColor {
    switch (_verdict) {
      case 'VERIFIED':
        return green;
      case 'REJECTED':
        return red;
      default:
        return amber;
    }
  }

  @override
  Widget build(BuildContext context) {
    final explanation = _verificationExplanation?.trim();

    return Scaffold(
      backgroundColor: background,
      appBar: AppBar(
        backgroundColor: panel,
        foregroundColor: Colors.white,
        title: const Text('Fix Preview'),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1400),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    widget.projectName,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 26,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    widget.filePath,
                    style: const TextStyle(
                      color: muted,
                      fontFamily: 'monospace',
                    ),
                  ),
                  const SizedBox(height: 20),

                  _warningCard(),

                  const SizedBox(height: 20),

                  Wrap(
                    crossAxisAlignment: WrapCrossAlignment.center,
                    spacing: 12,
                    runSpacing: 8,
                    children: [
                      const Text(
                        'Verification status',
                        style: TextStyle(
                          color: Colors.white,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      _statusBadge(_verdict, _verdictColor),
                    ],
                  ),

                  const SizedBox(height: 12),

                  _messageCard(
                    explanation != null && explanation.isNotEmpty
                        ? explanation
                        : 'No explanation was returned by the backend.',
                    _verdictColor,
                  ),

                  if (_originalCodeModified == false) ...[
                    const SizedBox(height: 10),
                    _messageCard(
                      'Backend reports that the original source was not modified.',
                      green,
                    ),
                  ],

                  if (_originalCodeModified == true) ...[
                    const SizedBox(height: 10),
                    _messageCard(
                      'Warning: backend reported a source modification. '
                      'Review your workspace before continuing.',
                      red,
                    ),
                  ],

                  if (_error != null) ...[
                    const SizedBox(height: 16),
                    _messageCard(_error!, red),
                  ],

                  const SizedBox(height: 24),

                  LayoutBuilder(
                    builder: (context, constraints) {
                      final before = _codePanel(
                        title: 'BEFORE',
                        code:
                            _originalCode ??
                            'Original source will be loaded when you generate the fix.',
                        accent: red,
                      );

                      final after = _codePanel(
                        title: 'AFTER',
                        code:
                            _proposedCode ??
                            'Generate a fix to see the proposed code.',
                        accent: green,
                      );

                      if (constraints.maxWidth < 850) {
                        return Column(
                          children: [before, const SizedBox(height: 16), after],
                        );
                      }

                      return Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(child: before),
                          const SizedBox(width: 16),
                          Expanded(child: after),
                        ],
                      );
                    },
                  ),

                  const SizedBox(height: 24),

                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    alignment: WrapAlignment.spaceBetween,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      OutlinedButton.icon(
                        onPressed: () => Navigator.pop(context),
                        icon: const Icon(Icons.arrow_back),
                        label: const Text('Back'),
                      ),

                      FilledButton.icon(
                        onPressed:
                            _proposedCode == null || _loading || _downloading
                            ? null
                            : _downloadFix,
                        style: FilledButton.styleFrom(
                          backgroundColor: green,
                          foregroundColor: const Color(0xFF0B1020),
                          padding: const EdgeInsets.symmetric(
                            horizontal: 20,
                            vertical: 16,
                          ),
                        ),
                        icon: _downloading
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(Icons.download),
                        label: Text(
                          _downloading ? 'Downloading...' : 'Download Fix',
                        ),
                      ),

                      FilledButton.icon(
                        onPressed: _loading || _downloading
                            ? null
                            : _generateFix,
                        style: FilledButton.styleFrom(
                          backgroundColor: purple,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(
                            horizontal: 20,
                            vertical: 16,
                          ),
                        ),
                        icon: _loading
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(Icons.auto_awesome),
                        label: Text(
                          _loading ? 'Generating...' : 'Generate Fix',
                        ),
                      ),
                    ],
                  ),

                  const SizedBox(height: 12),

                  const Text(
                    'Review and test the proposed code before using it. '
                    'A VERIFIED status does not replace your own testing.',
                    style: TextStyle(color: muted, fontSize: 12),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _warningCard() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: amber.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: amber.withValues(alpha: 0.45)),
      ),
      child: const Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline, color: amber),
          SizedBox(width: 12),
          Expanded(
            child: Text(
              'Preview only: the original source file is not written by '
              'this screen. The proposed fix is shown for review.',
              style: TextStyle(color: Colors.white),
            ),
          ),
        ],
      ),
    );
  }

  Widget _statusBadge(String text, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withValues(alpha: 0.6)),
      ),
      child: Text(
        text,
        style: TextStyle(
          color: color,
          fontWeight: FontWeight.bold,
          fontSize: 12,
        ),
      ),
    );
  }

  Widget _messageCard(String message, Color color) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.08),
        border: Border.all(color: color.withValues(alpha: 0.4)),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Text(message, style: TextStyle(color: color)),
    );
  }

  Widget _codePanel({
    required String title,
    required String code,
    required Color accent,
  }) {
    return Container(
      width: double.infinity,
      decoration: BoxDecoration(
        color: panel,
        border: Border.all(color: border),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              border: Border(bottom: BorderSide(color: border)),
            ),
            child: Row(
              children: [
                Icon(Icons.code, color: accent, size: 18),
                const SizedBox(width: 8),
                Text(
                  title,
                  style: TextStyle(color: accent, fontWeight: FontWeight.bold),
                ),
              ],
            ),
          ),
          Container(
            width: double.infinity,
            constraints: const BoxConstraints(minHeight: 240),
            padding: const EdgeInsets.all(16),
            child: SelectableText(
              code,
              style: const TextStyle(
                color: Colors.white,
                fontFamily: 'monospace',
                fontSize: 12,
                height: 1.6,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
