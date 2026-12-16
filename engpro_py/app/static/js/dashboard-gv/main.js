// Nạp sau cùng: nối menu với từng mục và mở đúng mục theo địa chỉ
const SECTION_LOADERS = {
  courses: loadGVCourses, lectures: loadGVLectures, materials: loadGVMaterials, tests: loadGVTests,
  students: loadGVStudents, results: loadGVResults, feedback: loadGVFeedback, qa: () => loadGVQuestions(),
};

function onSection(id) {
  if (id !== 'course-edit' && /^#course-\d+$/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search);
  SECTION_LOADERS[id]?.();
}

refreshQaBadge();
openQaFromHash();
openCourseFromHash();
loadGVCourses();   // trang Tổng quan cần trạng thái các khóa học
