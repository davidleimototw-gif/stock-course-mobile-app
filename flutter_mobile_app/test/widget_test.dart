import 'package:flutter_test/flutter_test.dart';
import 'package:stock_course_app/course_engine.dart';

void main() {
  test('Weinstein round/half-number stop offset works cleanly', () {
    expect(CourseEngine.roundStopOffset(18.02), 17.88);
    expect(CourseEngine.roundStopOffset(18.52), 18.38);
    expect(CourseEngine.roundStopOffset(193.88), 193.88);
  });
}
