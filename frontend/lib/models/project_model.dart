
class ProjectModel {
  final String id;
  final String name;
  final String baseApiUrl;
  final String description;
  final DateTime createdAt;
  final bool hasBaseline;
  final bool hasSource;

  const ProjectModel({
    required this.id,
    required this.name,
    required this.baseApiUrl,
    required this.description,
    required this.createdAt,
    this.hasBaseline = false,
    this.hasSource = false,
  });

  factory ProjectModel.fromJson(Map<String, dynamic> json) {
    return ProjectModel(
      id: (json['id'] ?? json['project_id'] ?? '').toString(),
      name: (json['name'] ?? 'Unnamed Project').toString(),
      baseApiUrl: (json['repository_url'] ?? '').toString(),
      description: (json['description'] ?? '').toString(),
      createdAt: DateTime.tryParse(
            (json['created_at'] ?? '').toString(),
          ) ??
          DateTime.now(),
      hasBaseline: json['has_baseline'] == true,
      hasSource: json['has_source'] == true,
    );
  }
}