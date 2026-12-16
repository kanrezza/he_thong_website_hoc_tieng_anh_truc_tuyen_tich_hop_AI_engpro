// Nạp sau cùng: nối menu với từng mục và mở đúng mục theo địa chỉ
const SECTION_LOADERS = {
  teachers: loadTeachers, students: loadStudents, courses: loadCourses, approve: loadApprove, enrollments: loadEnrollments,
  categories: loadCategories, contact: loadContactMessages, 'test-thu': () => loadAdminTests('test_thu'), 'luyen-de': () => loadAdminTests('luyen_de'),
  writing: () => { loadWritingFlags(); loadWritingPrompts(); }, ai: loadAiUsage,
};

function onSection(id) { SECTION_LOADERS[id]?.(); }

// Địa chỉ từ thông báo: #approve-ID mở thẳng hộp xem nội dung khóa học, #contact, #ai... mở thẳng mục đó
function openFromHash() {
  const course = location.hash.match(/^#approve-(\d+)$/);
  if (course) {
    showSection('approve');
    openCourseReview(Number(course[1]));
    return;
  }
  const section = location.hash.slice(1);
  if (/^[a-z-]+$/.test(section) && document.getElementById('section-' + section)) showSection(section);
}
window.addEventListener('hashchange', openFromHash);

initOverview();
openFromHash();
