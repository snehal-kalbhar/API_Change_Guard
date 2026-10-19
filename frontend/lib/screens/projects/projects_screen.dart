
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../models/project_model.dart';
import '../../providers/project_provider.dart';
import '../fix_input_screen.dart';
import 'add_project_screen.dart';
import 'project_comparison_screen.dart';

class ProjectsScreen extends StatefulWidget {
  const ProjectsScreen({super.key});

  @override
  State<ProjectsScreen> createState() => _ProjectsScreenState();
}

class _ProjectsScreenState extends State<ProjectsScreen> {
  @override
  void initState() {
    super.initState();

    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        context.read<ProjectProvider>().loadProjects();
      }
    });
  }

  void _openFixPreview(ProjectModel project) {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => FixInputScreen(project: project),
      ),
    );
  }

  void _openApiComparison(ProjectModel project) {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => ProjectComparisonScreen(project: project),
      ),
    );
  }

  Future<void> _uploadSourceZip(ProjectModel project) async {
    final projectProvider = context.read<ProjectProvider>();
    final messenger = ScaffoldMessenger.of(context);

    try {
      final files = await FilePicker.pickFiles(
        type: FileType.custom,
        allowedExtensions: ['zip'],
      );

      if (files.isEmpty || !mounted) return;

      final file = files.single;
      final bytes = await file.readAsBytes();

      if (!mounted) return;

      if (bytes.isEmpty) {
        messenger.showSnackBar(
          const SnackBar(
            content: Text('Unable to read the selected ZIP file.'),
          ),
        );
        return;
      }

      final response = await projectProvider.uploadProjectSource(
        projectId: project.id,
        bytes: bytes,
        fileName: file.name,
      );

      if (!mounted) return;

      messenger.showSnackBar(
        SnackBar(
          content: Text(
            response['message']?.toString() ??
                'Source ZIP uploaded successfully.',
          ),
        ),
      );
    } catch (error) {
      if (!mounted) return;

      messenger.showSnackBar(
        SnackBar(
          content: Text('ZIP upload failed: $error'),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<ProjectProvider>();
    final List<ProjectModel> projects = provider.projects;

    return Scaffold(
      appBar: AppBar(
        title: const Text('My Projects'),
      ),
      body: provider.isLoading && projects.isEmpty
          ? const Center(
              child: CircularProgressIndicator(),
            )
          : provider.errorMessage != null && projects.isEmpty
              ? Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(provider.errorMessage!),
                      const SizedBox(height: 12),
                      ElevatedButton(
                        onPressed: () {
                          context.read<ProjectProvider>().loadProjects();
                        },
                        child: const Text('Retry'),
                      ),
                    ],
                  ),
                )
              : projects.isEmpty
                  ? const Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.folder_open,
                            size: 64,
                            color: Colors.grey,
                          ),
                          SizedBox(height: 16),
                          Text(
                            'No projects yet',
                            style: TextStyle(fontSize: 18),
                          ),
                          SizedBox(height: 8),
                          Text(
                            'Add your first API project to get started.',
                          ),
                        ],
                      ),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(16),
                      itemCount: projects.length,
                      itemBuilder: (context, index) {
                        final project = projects[index];

                        return Card(
                          margin: const EdgeInsets.only(bottom: 12),
                          child: ListTile(
                            leading: const CircleAvatar(
                              child: Icon(Icons.api),
                            ),
                            title: Text(project.name),
                            subtitle: Text(
                              project.baseApiUrl,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                            trailing: Wrap(
                              spacing: 8,
                              children: [
                                IconButton(
                                  tooltip: 'Upload Source ZIP',
                                  icon: const Icon(Icons.folder_zip),
                                  onPressed: () {
                                    _uploadSourceZip(project);
                                  },
                                ),
                                IconButton(
                                  tooltip: 'Compare API',
                                  icon: const Icon(Icons.compare_arrows),
                                  onPressed: () {
                                    _openApiComparison(project);
                                  },
                                ),
                              ],
                            ),
                            onTap: () {
                              _openFixPreview(project);
                            },
                          ),
                        );
                      },
                    ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (_) => const AddProjectScreen(),
            ),
          );
        },
        icon: const Icon(Icons.add),
        label: const Text('Add Project'),
      ),
    );
  }
}
