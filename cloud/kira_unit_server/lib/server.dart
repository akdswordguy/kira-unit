import 'src/generated/serverpod.dart';
import 'src/web/web_app.dart';

/// Starts the server: the API for shared runs and the web page.
void run(List<String> args) async {
  final pod = Serverpod(args);
  addWebApp(pod);
  await pod.start();
}
