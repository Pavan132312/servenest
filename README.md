# ServeNest 🏠🔧

> A static front-end prototype for exploring a home-services marketplace concept.

![ServeNest](https://img.shields.io/badge/ServeNest-Home%20Services-1A5276?style=for-the-badge)
![HTML](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)

## 🔗 Live Demo
**[https://Pavan132312.github.io/servenest](https://Pavan132312.github.io/servenest)**

---

## 📌 About The Project

**ServeNest** demonstrates how homeowners could discover service workers in Karnataka. It is hosted on GitHub Pages and has no backend, database, real authentication, worker verification, messaging, or payment processing.

The included profiles, phone numbers, prices, ratings, and reviews are sample data. Guest visitors can browse and filter the catalogue; account and booking interactions are local demonstrations only.

---

## ✨ Features

### 🏠 For Users
- Register and login with location details
- Browse and filter workers by service, city, and availability
- View detailed worker profiles with ratings and reviews
- Try a simulated booking with date, time, and address
- Try demo job posting, reviews, and booking history

### 🔧 For Workers
- Register with skill, experience, price, and location
- Toggle availability status (Available / Busy)
- Try the worker dashboard, bookings, and job application flows
- View demo ratings and reviews
- Update profile details anytime

### 🛡️ Admin interface
- An admin dashboard mock-up is included, but there is no secure admin authentication or production admin access.

---

## 🛠️ Tech Stack

| Technology | Usage |
|---|---|
| HTML5 | Page structure and layout |
| CSS3 | Styling, responsive design, animations |
| JavaScript (ES6+) | App logic and DOM interactions |
| localStorage | Demo data in the current browser only |
| sessionStorage | Temporary demo sign-in state in the current browser |

---

## 📁 Project Structure

```
servenest/
├── index.html              ← Home page with search and service categories
├── login.html              ← Demo registration and login for users and workers
├── user-dashboard.html     ← User: browse, book, post jobs, my bookings
├── worker-dashboard.html   ← Worker: profile, job alerts, bookings, reviews
├── admin-dashboard.html    ← Admin: view all users, workers, bookings
├── worker-profile.html     ← Public worker profile with ratings and Book Now
├── bookings.html           ← Standalone bookings page with filter tabs
├── style.css               ← Complete styling for all pages
└── app.js                  ← All data, storage helpers, and utility functions
```

---

## 🚀 Getting Started

### Run Locally
1. Clone the repository:
```bash
git clone https://github.com/Pavan132312/servenest.git
```
2. Open the folder in VS Code
3. Install the **Live Server** extension
4. Right-click `index.html` → **Open with Live Server**

### Important limitations
- GitHub Pages serves static files. Each visitor has separate browser storage, so accounts, workers, bookings, and jobs do not sync between visitors or devices.
- Passwords are stored in browser storage in this prototype. Do not use real credentials or personal information.
- Booking and payment actions do not contact workers or process payments. Do not treat the sample profiles, ratings, or prices as real or verified.
- Real deployment requires a backend with secure authentication, shared storage, worker verification, and booking notifications. Client-side role checks are not security controls.

---

## 📸 Pages Overview

| Page | Description |
|---|---|
| Home | Hero section, search bar, service categories, top workers |
| Login / Register | Role-based registration for User, Worker |
| User Dashboard | Browse workers, post jobs, manage bookings |
| Worker Dashboard | Manage profile, view job alerts, track bookings |
| Admin Dashboard | Platform overview and management |
| Worker Profile | Public profile with reviews and Book Now button |
| My Bookings | Full booking history with filter tabs |

---

## 💡 Key Highlights

- **Static demo** — runs in the browser using localStorage
- **Demo roles** — User and Worker views are available for interaction
- **Demo ratings and job board** — activity stays in the current browser
- **Mobile responsive** — Works on all screen sizes

---

## 👨‍💻 Author

**Pavan V**
- GitHub: [@Pavan132312](https://github.com/Pavan132312)
- Email: pavanv9980@gmail.com
- LinkedIn: [linkedin.com/in/pavan-v-167057312](https://linkedin.com/in/pavan-v-167057312)

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

⭐ If you found this project helpful, please give it a star on GitHub!
