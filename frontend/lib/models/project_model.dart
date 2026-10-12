class ProjectModel {
  final String id;
  final String name;
  final String baseApiUrl;
  final String description;
  final DateTime createdAt;

  const ProjectModel({
    required this.id,
    required this.name,
    required this.baseApiUrl,
    required this.description,
    required this.createdAt,
  });
}
