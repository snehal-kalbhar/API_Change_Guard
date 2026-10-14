import 'dart:convert';

import 'package:flutter/material.dart';

import '../models/project_model.dart';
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
  final _formKey = GlobalKey<FormState>();

  final _filePathController = TextEditingController();
  final _sourceCodeController = TextEditingController();
  final _apiChangeController = TextEditingController(
    text: '{"changes": []}',
  );

  @override
  void dispose() {
    _filePathController.dispose();
    _sourceCodeController.dispose();
    _apiChangeController.dispose();
    super.dispose();
  }

  void _openPreview() {
    if (!_formKey.currentState!.validate()) return;

    try {
      final decoded = jsonDecode(_apiChangeController.text);

      if (decoded is! Map<String, dynamic> ||
          decoded['changes'] is! List ||
          (decoded['changes'] as List).isEmpty) {
        throw const FormatException(
          'API change must contain a non-empty changes list.',
        );
      }

      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => FixPreviewScreen(
            projectId: widget.project.id,
            projectName: widget.project.name,
            filePath: _filePathController.text.trim(),
            originalCode: _sourceCodeController.text,
            apiChange: decoded,
          ),
        ),
      );
    } on FormatException catch (error) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Invalid API change JSON: ${error.message}'),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Prepare Fix • ${widget.project.name}'),
      ),
      body: SafeArea(
        child: Form(
          key: _formKey,
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              const Text(
                'Fix Preview Input',
                style: TextStyle(
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'Enter the affected file, its original source code, '
                'and the actual API change data.',
              ),
              const SizedBox(height: 24),
              TextFormField(
                controller: _filePathController,
                decoration: const InputDecoration(
                  labelText: 'File path',
                  hintText: 'lib/services/api_service.dart',
                  border: OutlineInputBorder(),
                ),
                validator: (value) =>
                    value == null || value.trim().isEmpty
                        ? 'Enter the affected file path'
                        : null,
              ),
              const SizedBox(height: 16),
              TextFormField(
                controller: _sourceCodeController,
                minLines: 8,
                maxLines: 14,
                decoration: const InputDecoration(
                  labelText: 'Original source code',
                  hintText: 'Paste the original code here',
                  alignLabelWithHint: true,
                  border: OutlineInputBorder(),
                ),
                validator: (value) =>
                    value == null || value.trim().isEmpty
                        ? 'Paste the original source code'
                        : null,
              ),
              const SizedBox(height: 16),
              TextFormField(
                controller: _apiChangeController,
                minLines: 5,
                maxLines: 10,
                decoration: const InputDecoration(
                  labelText: 'API change JSON',
                  hintText: '{"changes": [...]}',
                  alignLabelWithHint: true,
                  border: OutlineInputBorder(),
                ),
                validator: (value) {
                  if (value == null || value.trim().isEmpty) {
                    return 'Enter API change JSON';
                  }

                  try {
                    jsonDecode(value);
                    return null;
                  } on FormatException {
                    return 'Enter valid JSON';
                  }
                },
              ),
              const SizedBox(height: 20),
              FilledButton.icon(
                onPressed: _openPreview,
                icon: const Icon(Icons.preview),
                label: const Text('Continue to Fix Preview'),
              ),
              const SizedBox(height: 12),
              const Text(
                'Use real API change data from your project. '
                'The preview should not overwrite the original file.',
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }
}