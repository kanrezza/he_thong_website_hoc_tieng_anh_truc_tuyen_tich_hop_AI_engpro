# Bản đồ route: server.js → engpro_py

Tệp này sinh tự động bằng `uv run python tools/route_map.py`, đừng sửa tay.

**Tiến độ: 190/190 route đã có trong bản Python.**

| Nhóm | Số route | Đã chuyển |
|---|---:|---:|
| [`admin`](#admin) | 54 | 54 |
| [`gv`](#gv) | 49 | 49 |
| [`user`](#user) | 41 | 41 |
| [`auth`](#auth) | 9 | 9 |
| [`ai`](#ai) | 5 | 5 |
| [`writing`](#writing) | 5 | 5 |
| [`(trang & tệp)`](#trang--tệp) | 4 | 4 |
| [`payments`](#payments) | 4 | 4 |
| [`courses`](#courses) | 3 | 3 |
| [`lectures`](#lectures) | 3 | 3 |
| [`lecture-questions`](#lecture-questions) | 3 | 3 |
| [`public`](#public) | 2 | 2 |
| [`placement`](#placement) | 2 | 2 |
| [`notifications`](#notifications) | 2 | 2 |
| [`contact`](#contact) | 1 | 1 |
| [`media-config`](#media-config) | 1 | 1 |
| [`lecture-answers`](#lecture-answers) | 1 | 1 |
| [`sections`](#sections) | 1 | 1 |

## admin

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/admin/admin-tests` | 1723 |
| ✅ | `POST` | `/api/admin/admin-tests` | 1738 |
| ✅ | `DELETE` | `/api/admin/admin-tests/:id` | 1781 |
| ✅ | `PUT` | `/api/admin/admin-tests/:id` | 1760 |
| ✅ | `DELETE` | `/api/admin/admin-tests/:id/questions` | 3836 |
| ✅ | `GET` | `/api/admin/admin-tests/:id/questions` | 3824 |
| ✅ | `GET` | `/api/admin/admin-tests/:id/stats` | 4656 |
| ✅ | `GET` | `/api/admin/admin-tests/:testId/content` | 4033 |
| ✅ | `POST` | `/api/admin/admin-tests/:testId/questions` | 4113 |
| ✅ | `DELETE` | `/api/admin/admin-tests/:testId/questions/:qId` | 4324 |
| ✅ | `POST` | `/api/admin/admin-tests/:testId/questions/bulk` | 4262 |
| ✅ | `POST` | `/api/admin/admin-tests/:testId/questions/generate` | 4200 |
| ✅ | `POST` | `/api/admin/admin-tests/:testId/questions/import-file` | 4171 |
| ✅ | `GET` | `/api/admin/admin-tests/:testId/questions/import-template` | 4144 |
| ✅ | `POST` | `/api/admin/admin-tests/:testId/sections` | 4039 |
| ✅ | `DELETE` | `/api/admin/admin-tests/:testId/sections/:sid` | 4072 |
| ✅ | `PUT` | `/api/admin/admin-tests/:testId/sections/:sid` | 4058 |
| ✅ | `DELETE` | `/api/admin/admin-tests/:testId/sections/:sid/audio` | 4101 |
| ✅ | `POST` | `/api/admin/admin-tests/:testId/sections/:sid/audio` | 4082 |
| ✅ | `GET` | `/api/admin/ai-usage` | 6687 |
| ✅ | `GET` | `/api/admin/analytics` | 1389 |
| ✅ | `GET` | `/api/admin/categories` | 1633 |
| ✅ | `POST` | `/api/admin/categories` | 1646 |
| ✅ | `DELETE` | `/api/admin/categories/:id` | 1669 |
| ✅ | `PUT` | `/api/admin/categories/:id` | 1660 |
| ✅ | `GET` | `/api/admin/contact-messages` | 897 |
| ✅ | `PUT` | `/api/admin/contact-messages/:id` | 995 |
| ✅ | `POST` | `/api/admin/contact-messages/:id/reply` | 932 |
| ✅ | `GET` | `/api/admin/courses` | 1794 |
| ✅ | `DELETE` | `/api/admin/courses/:id` | 1905 |
| ✅ | `PUT` | `/api/admin/courses/:id` | 1853 |
| ✅ | `GET` | `/api/admin/courses/:id/outline` | 1836 |
| ✅ | `GET` | `/api/admin/courses/:id/students` | 1950 |
| ✅ | `GET` | `/api/admin/enrollments` | 3591 |
| ✅ | `PUT` | `/api/admin/enrollments/:id` | 3613 |
| ✅ | `GET` | `/api/admin/pending-counts` | 1494 |
| ✅ | `POST` | `/api/admin/reminders/run` | 5371 |
| ✅ | `GET` | `/api/admin/revenue` | 1339 |
| ✅ | `PUT` | `/api/admin/reviews/:id` | 1325 |
| ✅ | `GET` | `/api/admin/stats` | 1471 |
| ✅ | `GET` | `/api/admin/students-progress` | 5675 |
| ✅ | `GET` | `/api/admin/tests/:id/content` | 1825 |
| ✅ | `GET` | `/api/admin/users` | 1509 |
| ✅ | `POST` | `/api/admin/users` | 1524 |
| ✅ | `DELETE` | `/api/admin/users/:id` | 1583 |
| ✅ | `PUT` | `/api/admin/users/:id` | 1562 |
| ✅ | `GET` | `/api/admin/users/:id/progress` | 1966 |
| ✅ | `POST` | `/api/admin/users/:id/toggle` | 1617 |
| ✅ | `GET` | `/api/admin/writing-flags` | 6726 |
| ✅ | `GET` | `/api/admin/writing-prompts` | 6632 |
| ✅ | `POST` | `/api/admin/writing-prompts` | 6643 |
| ✅ | `DELETE` | `/api/admin/writing-prompts/:id` | 6674 |
| ✅ | `PUT` | `/api/admin/writing-prompts/:id` | 6659 |
| ✅ | `GET` | `/api/admin/writing/:id` | 6742 |

## gv

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/gv/courses` | 2201 |
| ✅ | `POST` | `/api/gv/courses` | 2220 |
| ✅ | `DELETE` | `/api/gv/courses/:id` | 2267 |
| ✅ | `PUT` | `/api/gv/courses/:id` | 2239 |
| ✅ | `GET` | `/api/gv/courses/:id/lectures` | 2366 |
| ✅ | `GET` | `/api/gv/courses/:id/outline` | 2292 |
| ✅ | `PUT` | `/api/gv/courses/:id/schedule` | 2346 |
| ✅ | `GET` | `/api/gv/courses/:id/student-progress` | 5600 |
| ✅ | `POST` | `/api/gv/courses/:id/submit` | 2303 |
| ✅ | `POST` | `/api/gv/courses/:id/withdraw` | 2331 |
| ✅ | `POST` | `/api/gv/enrollments/complete` | 2871 |
| ✅ | `GET` | `/api/gv/feedback` | 2736 |
| ✅ | `POST` | `/api/gv/feedback` | 2754 |
| ✅ | `DELETE` | `/api/gv/feedback/:id` | 2795 |
| ✅ | `PUT` | `/api/gv/feedback/:id` | 2780 |
| ✅ | `GET` | `/api/gv/lectures` | 2381 |
| ✅ | `POST` | `/api/gv/lectures` | 2392 |
| ✅ | `DELETE` | `/api/gv/lectures/:id` | 2427 |
| ✅ | `PUT` | `/api/gv/lectures/:id` | 2413 |
| ✅ | `DELETE` | `/api/gv/lectures/:id/video` | 2514 |
| ✅ | `POST` | `/api/gv/lectures/:id/video` | 2497 |
| ✅ | `PUT` | `/api/gv/lectures/:id/week` | 2453 |
| ✅ | `GET` | `/api/gv/materials` | 2553 |
| ✅ | `POST` | `/api/gv/materials` | 2564 |
| ✅ | `DELETE` | `/api/gv/materials/:id` | 2588 |
| ✅ | `GET` | `/api/gv/questions` | 5288 |
| ✅ | `GET` | `/api/gv/results` | 2927 |
| ✅ | `PUT` | `/api/gv/reviews/:id/reply` | 1299 |
| ✅ | `GET` | `/api/gv/stats` | 5570 |
| ✅ | `GET` | `/api/gv/students` | 2905 |
| ✅ | `GET` | `/api/gv/tests` | 2648 |
| ✅ | `POST` | `/api/gv/tests` | 2668 |
| ✅ | `DELETE` | `/api/gv/tests/:id` | 2714 |
| ✅ | `PUT` | `/api/gv/tests/:id` | 2691 |
| ✅ | `DELETE` | `/api/gv/tests/:id/questions` | 3800 |
| ✅ | `GET` | `/api/gv/tests/:id/questions` | 3781 |
| ✅ | `GET` | `/api/gv/tests/:id/stats` | 4639 |
| ✅ | `GET` | `/api/gv/tests/:testId/content` | 4033 |
| ✅ | `POST` | `/api/gv/tests/:testId/questions` | 4113 |
| ✅ | `DELETE` | `/api/gv/tests/:testId/questions/:qId` | 4324 |
| ✅ | `POST` | `/api/gv/tests/:testId/questions/bulk` | 4262 |
| ✅ | `POST` | `/api/gv/tests/:testId/questions/generate` | 4200 |
| ✅ | `POST` | `/api/gv/tests/:testId/questions/import-file` | 4171 |
| ✅ | `GET` | `/api/gv/tests/:testId/questions/import-template` | 4144 |
| ✅ | `POST` | `/api/gv/tests/:testId/sections` | 4039 |
| ✅ | `DELETE` | `/api/gv/tests/:testId/sections/:sid` | 4072 |
| ✅ | `PUT` | `/api/gv/tests/:testId/sections/:sid` | 4058 |
| ✅ | `DELETE` | `/api/gv/tests/:testId/sections/:sid/audio` | 4101 |
| ✅ | `POST` | `/api/gv/tests/:testId/sections/:sid/audio` | 4082 |

## user

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `POST` | `/api/user/2fa/disable` | 3548 |
| ✅ | `POST` | `/api/user/2fa/enable` | 3529 |
| ✅ | `POST` | `/api/user/2fa/setup` | 3515 |
| ✅ | `DELETE` | `/api/user/account` | 3565 |
| ✅ | `GET` | `/api/user/admin-tests/:id` | 4735 |
| ✅ | `POST` | `/api/user/admin-tests/:id/start` | 4763 |
| ✅ | `POST` | `/api/user/admin-tests/:id/submit` | 4794 |
| ✅ | `PUT` | `/api/user/attempts/:id` | 4819 |
| ✅ | `DELETE` | `/api/user/avatar` | 3419 |
| ✅ | `POST` | `/api/user/avatar` | 3392 |
| ✅ | `GET` | `/api/user/contact-messages` | 959 |
| ✅ | `POST` | `/api/user/contact-messages/:id/reply` | 974 |
| ✅ | `GET` | `/api/user/courses` | 2990 |
| ✅ | `GET` | `/api/user/courses/:id` | 3177 |
| ✅ | `GET` | `/api/user/courses/:id/completion` | 3102 |
| ✅ | `GET` | `/api/user/courses/:id/feedback` | 2824 |
| ✅ | `DELETE` | `/api/user/courses/:id/review` | 1287 |
| ✅ | `PUT` | `/api/user/courses/:id/review` | 1253 |
| ✅ | `POST` | `/api/user/email/send-code` | 828 |
| ✅ | `POST` | `/api/user/email/verify` | 843 |
| ✅ | `POST` | `/api/user/enroll/:courseId` | 2956 |
| ✅ | `GET` | `/api/user/learning` | 4945 |
| ✅ | `POST` | `/api/user/lectures/:id/complete` | 3244 |
| ✅ | `POST` | `/api/user/lectures/:id/progress` | 3266 |
| ✅ | `PUT` | `/api/user/password` | 3446 |
| ✅ | `POST` | `/api/user/password/send-code` | 3431 |
| ✅ | `GET` | `/api/user/payments/:txnRef` | 3761 |
| ✅ | `GET` | `/api/user/placement-results` | 4926 |
| ✅ | `GET` | `/api/user/profile` | 3331 |
| ✅ | `PUT` | `/api/user/profile` | 3352 |
| ✅ | `GET` | `/api/user/progress-summary` | 3016 |
| ✅ | `GET` | `/api/user/results` | 5411 |
| ✅ | `GET` | `/api/user/results/:kind/:id` | 5480 |
| ✅ | `POST` | `/api/user/sessions/logout-others` | 3469 |
| ✅ | `PUT` | `/api/user/settings` | 3496 |
| ✅ | `GET` | `/api/user/tests/:id` | 4735 |
| ✅ | `POST` | `/api/user/tests/:id/start` | 4763 |
| ✅ | `POST` | `/api/user/tests/:id/submit` | 4794 |
| ✅ | `GET` | `/api/user/writing` | 7219 |
| ✅ | `GET` | `/api/user/writing/:id` | 7232 |
| ✅ | `POST` | `/api/user/writing/:id/regrade` | 7194 |

## auth

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `POST` | `/api/auth/login` | 559 |
| ✅ | `POST` | `/api/auth/login/2fa` | 614 |
| ✅ | `POST` | `/api/auth/logout` | 668 |
| ✅ | `GET` | `/api/auth/mail-status` | 769 |
| ✅ | `GET` | `/api/auth/me` | 1010 |
| ✅ | `POST` | `/api/auth/password/forgot` | 773 |
| ✅ | `POST` | `/api/auth/password/reset` | 808 |
| ✅ | `POST` | `/api/auth/password/verify` | 797 |
| ✅ | `POST` | `/api/auth/register` | 1023 |

## ai

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `POST` | `/api/ai/explain` | 5909 |
| ✅ | `GET` | `/api/ai/insights` | 6225 |
| ✅ | `POST` | `/api/ai/insights` | 6250 |
| ✅ | `POST` | `/api/ai/lectures/:id/ask` | 6504 |
| ✅ | `GET` | `/api/ai/status` | 5845 |

## writing

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/writing/prompts` | 6753 |
| ✅ | `GET` | `/api/writing/prompts/:id` | 6782 |
| ✅ | `POST` | `/api/writing/prompts/:id/submit` | 7167 |
| ✅ | `POST` | `/api/writing/prompts/mine` | 7125 |
| ✅ | `DELETE` | `/api/writing/prompts/mine/:id` | 7150 |

## (trang & tệp)

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/` | 92 |
| ✅ | `GET` | `/index.html` | 92 |
| ✅ | `GET` | `/uploads/cv/:file` | 142 |
| ✅ | `GET` | `/uploads/materials/:file` | 119 |

## payments

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/payments/config` | 3658 |
| ✅ | `POST` | `/api/payments/vnpay/create` | 3661 |
| ✅ | `GET` | `/api/payments/vnpay/ipn` | 3748 |
| ✅ | `GET` | `/api/payments/vnpay/return` | 3735 |

## courses

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/courses` | 1084 |
| ✅ | `GET` | `/api/courses/:id` | 1145 |
| ✅ | `GET` | `/api/courses/:id/reviews` | 1218 |

## lectures

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/lectures/:id/questions` | 5159 |
| ✅ | `POST` | `/api/lectures/:id/questions` | 5172 |
| ✅ | `GET` | `/api/lectures/:id/video` | 2527 |

## lecture-questions

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `DELETE` | `/api/lecture-questions/:id` | 5255 |
| ✅ | `PUT` | `/api/lecture-questions/:id` | 5234 |
| ✅ | `POST` | `/api/lecture-questions/:id/answers` | 5198 |

## public

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/public/admin-tests` | 1684 |
| ✅ | `GET` | `/api/public/home` | 1060 |

## placement

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/placement/:exam` | 4851 |
| ✅ | `POST` | `/api/placement/:exam/submit` | 4880 |

## notifications

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/notifications` | 5378 |
| ✅ | `POST` | `/api/notifications/read` | 5396 |

## contact

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `POST` | `/api/contact` | 863 |

## media-config

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/media-config` | 2470 |

## lecture-answers

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `DELETE` | `/api/lecture-answers/:id` | 5268 |

## sections

| | Phương thức | Đường dẫn | Dòng trong server.js |
|:-:|---|---|---:|
| ✅ | `GET` | `/api/sections/:sid/audio` | 5534 |
