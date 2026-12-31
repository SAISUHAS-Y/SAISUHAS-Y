<p>
<picture>
  <source media="(max-width: 600px)" srcset="./assets/banner-phone.svg" />
  <img src="./assets/banner.svg" width="100%" alt="SAI SUHAS Y, Software Engineer at Dhruv Technology &amp; System Solutions, India. Full stack developer with professional experience in .NET and React, and hands-on skills in Java and Spring Boot. Experience: building POS, CRM and HRMS products since October 2025. Skills: C#, .NET 10, MySQL, React, TypeScript and Tailwind CSS. Java projects: 38 projects, from first servlets to a Spring Boot REST API." />
</picture>
</p>

<p align="center">
  <a href="https://www.linkedin.com/in/saisuhas-y/"><img src="./assets/button-linkedin.svg" height="44" alt="Connect on LinkedIn" /></a>
  &nbsp;
  <a href="mailto:saisuhaskampli@gmail.com"><img src="./assets/button-email.svg" height="44" alt="Send me an email" /></a>
</p>

## About me

I'm a full stack software engineer with professional experience building business applications. Since October 2025 I've been developing frontend and backend features for three products: a restaurant point of sale, a CRM and an HRMS. I also have hands-on experience in Java backend development, with 38 projects in my public repositories covering JDBC, Hibernate, Spring and Spring Boot.

**My skills**

- **Backend development:** C# and .NET 10 at work, and Java with Spring Boot and Spring MVC in my own projects
- **Frontend development:** React, TypeScript and Tailwind CSS for modern interfaces, and HTML, CSS and JSP for server-rendered pages
- **REST APIs:** layered controllers, services and repositories, with consistent responses and central error handling
- **Databases:** MySQL, SQL queries, entity relationships and caching, using Hibernate, JPA, Spring Data JPA and JDBC
- **Business applications:** restaurant billing and orders, customer and sales workflows, and employee management

### At work

At [Dhruv Technology & System Solutions](https://www.dhruvtss.in/), I work on INNTRYX, the company's suite of business software. I contribute across the full stack, from the screens people use to the backend code and the MySQL data behind them.

Working on three products has given me experience with three different kinds of business user. A cashier in a busy restaurant needs something very different from a salesperson or an HR manager, so I start with how people work and turn that into software that is clear to use and easy to maintain.

### In my own repositories

I have six public Java repositories with 38 projects between them. Two are standalone applications, a REST API and a vehicle records portal, which you can read about under [Projects](#projects). The other four are practice repositories, each covering one part of Java backend development.

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./assets/repos-phone.svg" />
  <img src="./assets/repos.svg" width="100%" alt="Servlets-and-JSP, 6 projects: servlet lifecycle, a calculator, a car database using JDBC, and a student management system. Hibernate, 13 projects: every relationship type, HQL, native SQL and Criteria queries, two levels of caching, and a shopping cart. Spring-Core, 7 projects: dependency injection, autowiring, XML and annotation setup, and a player database with search and updates. Spring-MVC, 10 projects: from a first container example to a student app that adds, lists, finds, updates and deletes records." />
</picture>
</p>

I also have a private project, BloodFlow, a full-stack platform for managing a blood bank.

### What I'm learning

I started with core Java, SQL and JDBC, then moved on to servlets, Hibernate, Spring and Spring Boot, writing small projects for each topic before combining them into applications. Learning it in that order showed me what each framework takes care of, and why.

Right now I'm going deeper into:

- **Backend architecture:** separating responsibilities so a codebase stays easy to change as it grows
- **API design:** predictable endpoints, consistent responses and useful error messages
- **Modern frontend engineering:** typed, reusable React components
- **Software quality:** code that the next developer can read and maintain

## Experience

**Software Engineer at Dhruv Technology & System Solutions Private Limited**<br />
October 2025 – Present · India

I develop features across the INNTRYX suite, usually from the React screen through the .NET API to the MySQL tables behind it.

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./assets/products-phone.svg" />
  <img src="./assets/products.svg" width="100%" alt="INNTRYX POS: billing, kitchen orders, inventory and reports for restaurants, across dine-in, takeaway and delivery. INNTRYX CRM: customer relationships and the day-to-day workflows of sales teams. INNTRYX HRMS: employee records, attendance, leave and everyday workforce operations." />
</picture>
</p>

### What I've built in the HRMS

- **Attendance:** clock-in and break tracking, working hours and overtime calculations, correction requests, and location checks for clocking in
- **Leave and shift rosters:** leave screens and a leave calendar, date validation, and roster planning with shift changes
- **Reports:** more than 15 reports on attendance, leave, rosters and headcount, with search, filters, and CSV and PDF export
- **Dashboards:** role-based views for employees and HR, and a dashboard of key workforce figures and pending approvals
- **Onboarding and employee records:** setting up new organisations and employees, mobile number verification, identity and bank detail validation, profiles, and resignations

### What I've built in the POS

- **Public website:** responsive home, product, FAQ and contact pages that work well on phones, tablets and desktops
- **Faster loading:** splitting the app so public visitors download only the pages they need, with lighter image formats and fonts
- **Search visibility:** pre-rendered pages, structured data and sitemaps, with an automatic check that catches mistakes in the finished build
- **Demo booking:** letting restaurants ask for a demo at a date and time that suits them, with validation on the form
- **Connection to the HRMS:** API endpoints that bring a business's existing details and locations across from the POS, so they don't have to be entered again

### The CRM

The CRM gives sales teams one place to manage customer relationships and keep track of each sale. It uses the same foundations as the rest of the suite: a React and TypeScript frontend, .NET services and MySQL.

### How I work

- **Frontend:** React, TypeScript, Redux Toolkit and Tailwind CSS, with clear loading, error and retry states
- **Backend:** C# and .NET 10 web APIs in a layered structure, with Entity Framework Core, validation and role-based permissions
- **Database:** MySQL schema changes delivered as versioned migrations
- **Testing:** automated tests with xUnit on the backend and Vitest on the frontend
- **Teamwork:** turning approved designs into working features, with pull requests and task tracking in Azure DevOps

## Tech stack

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./assets/stack-phone.svg" />
  <img src="./assets/stack.svg" width="100%" alt="Backend at work: C#, .NET 10, MySQL. Frontend at work: React, TypeScript, Tailwind CSS. Java in my own projects: Java, Spring Boot, Spring, Hibernate, Maven." />
</picture>
</p>

## Projects

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./assets/projects-phone.svg" />
  <img src="./assets/projects.svg" width="100%" alt="User Profile Management: a REST API for creating, finding, updating and deleting user records, built with Java 21, Spring Boot 3.4, Spring Data JPA and MySQL. Vehicle Management Portal: a server-rendered web app for keeping vehicle records, built with Spring MVC, Hibernate, JSP and MySQL. BloodFlow: a full-stack platform for managing a blood bank, in a private repository." />
</picture>
</p>

<details>
<summary><b>How User Profile Management is built</b></summary>
<br />

- Controller, service and repository layers, with the service defined behind an interface
- One wrapper for successful responses, so clients always get a status, a message and the data in the same shape
- A central exception handler that turns a missing user into a clear 404 response
- Queries by ID, by name and by a range of marks, using Spring Data JPA

</details>

<details>
<summary><b>How Vehicle Management Portal is built</b></summary>
<br />

- Spring MVC configured in Java, with controller, service and repository layers
- JSP pages for adding, listing and updating vehicles
- Hibernate through the JPA EntityManager, with explicit transactions and MySQL for storage

</details>

## My Java full stack journey

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./assets/java-path-phone.svg" />
  <img src="./assets/java-path.svg" width="100%" alt="Foundations: 1. Core Java, with classes, inheritance, interfaces, collections and exceptions. 2. SQL and MySQL. 3. JDBC with prepared statements. Java on the web: 4. HTML and CSS. 5. Servlets and JSP, with a student management system. Frameworks: 6. Hibernate and JPA. 7. Spring Core. 8. Spring MVC. 9. Spring Boot, with REST APIs and Spring Data JPA. Full stack: 10. React with TypeScript and Tailwind CSS, used at work." />
</picture>
</p>

## Get in touch

If you'd like to talk about business software, .NET, React or Java, message me on [LinkedIn](https://www.linkedin.com/in/saisuhas-y/) or write to [saisuhaskampli@gmail.com](mailto:saisuhaskampli@gmail.com).
