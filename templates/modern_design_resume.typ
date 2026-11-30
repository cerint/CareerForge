// Modern 2-Column Design Resume Template in Typst
// Supports optional candidate profile photo, sidebar layout, gold accents (#B48A3C), and clean visual hierarchy.

#let modern-resume(
  name: "Alex Mercer",
  title: "Software Engineer & Data Specialist",
  email: "alex.mercer@example.com",
  phone: "+49 170 123 4567",
  address: "Hauptstraße 42, 10115 Berlin",
  location: "Berlin, Germany",
  citizenship: "Germany",
  dob: "01.01.1998",
  photo: none,
  summary: [],
  skills: (),
  experience: (),
  education: (),
  languages: (),
  licenses: (),
  body
) = [
  #set page(
    paper: "a4",
    margin: (x: 0cm, y: 0cm),
  )
  
  #set text(
    font: ("Arial", "Helvetica", "Helvetica Neue"),
    size: 9pt,
    fill: rgb("#222222"),
    spacing: 120%,
  )
  
  #set par(
    justify: false,
    leading: 0.65em,
  )

  #let accent-color = rgb("#B48A3C")
  #let sidebar-bg = rgb("#F5F3EF")
  #let dark-text = rgb("#1A1A1A")

  #grid(
    columns: (180pt, 1fr),
    rows: (1fr,),
    
    // LEFT SIDEBAR
    rect(
      width: 100%,
      height: 100%,
      fill: sidebar-bg,
      inset: (x: 14pt, y: 24pt),
      stroke: none,
    )[
      // Optional Photo Box
      #if photo != none [
        #align(center)[
          #block(
            width: 85pt,
            height: 85pt,
            radius: 50%,
            clip: true,
            stroke: 2pt + accent-color,
            image(photo, width: 100%, height: 100%, fit: "cover")
          )
        ]
        #v(10pt)
      ]

      // Name & Title
      #text(size: 15pt, weight: "bold", fill: accent-color)[#name] \
      #v(2pt)
      #text(size: 8.5pt, weight: "medium", fill: rgb("#555555"))[#title]

      #v(12pt)
      #line(length: 100%, stroke: 0.5pt + accent-color)
      #v(8pt)

      // Personal Details
      #text(size: 8.5pt, weight: "bold", fill: dark-text)[CONTACT & DETAILS] \
      #v(4pt)
      #text(size: 8pt)[
        *Location:* #location \
        *Address:* #address \
        *Phone:* #phone \
        *E-Mail:* #email \
        *Date of Birth:* #dob \
        *Citizenship:* #citizenship
      ]

      #v(12pt)
      #line(length: 100%, stroke: 0.5pt + accent-color)
      #v(8pt)

      // Skills Section
      #text(size: 8.5pt, weight: "bold", fill: dark-text)[SKILLS & TECH STACK] \
      #v(4pt)
      #for cat in skills [
        #text(size: 8pt, weight: "bold")[#cat.name] \
        #text(size: 7.5pt, fill: rgb("#444444"))[#cat.level] \
        #v(3pt)
      ]

      #v(12pt)
      #line(length: 100%, stroke: 0.5pt + accent-color)
      #v(8pt)

      // Languages Section
      #text(size: 8.5pt, weight: "bold", fill: dark-text)[LANGUAGES] \
      #v(4pt)
      #for lang in languages [
        #text(size: 8pt)[*#lang.name:* #lang.level] \
      ]
    ],

    // RIGHT MAIN CONTENT
    pad(
      top: 24pt, bottom: 24pt, left: 18pt, right: 20pt,
      [
        // Section Header Helper
        #let section-title(text-val) = [
          #v(6pt)
          #text(size: 10.5pt, weight: "bold", fill: accent-color)[#upper(text-val)]
          #v(-4pt)
          #line(length: 100%, stroke: 0.75pt + accent-color)
          #v(4pt)
        ]

        // Summary
        #if summary != [] [
          #section-title("Profile")
          #text(size: 8.5pt)[#summary]
          #v(6pt)
        ]

        // Experience
        #if experience.len() > 0 [
          #section-title("Professional Experience")
          #for exp in experience [
            #grid(
              columns: (1fr, auto),
              text(weight: "bold", size: 9.5pt)[#exp.company],
              text(style: "italic", size: 8pt, fill: rgb("#666666"))[#exp.period],
            )
            #if exp.role != "" [
              #text(weight: "medium", size: 8.5pt, fill: accent-color)[#exp.role] \
            ]
            #v(2pt)
            #for item in exp.bullets [
              #text(size: 8.5pt)[• #item] \
            ]
            #v(6pt)
          ]
        ]

        // Education
        #if education.len() > 0 [
          #section-title("Education")
          #for edu in education [
            #grid(
              columns: (1fr, auto),
              text(weight: "bold", size: 9pt)[#edu.degree],
              text(style: "italic", size: 8pt, fill: rgb("#666666"))[#edu.period],
            )
            #text(size: 8pt, style: "italic", fill: rgb("#444444"))[#edu.institution] \
            #v(4pt)
          ]
        ]

        #body
      ]
    )
  )
]

// Instantiation with sample open-source data
#show: modern-resume.with(
  name: "Alex Mercer",
  title: "Software Engineer & Data Specialist",
  email: "alex.mercer@example.com",
  phone: "+49 170 123 4567",
  address: "Hauptstraße 42, 10115 Berlin",
  location: "Berlin, Germany",
  photo: none,
  summary: [
    Results-driven Software Engineer and Data Specialist with experience designing, scaling, and maintaining high-performance distributed systems, Python microservices, and interactive analytics dashboards.
  ],
  skills: (
    (name: "Python", level: "Advanced Data Analysis & AsyncIO"),
    (name: "Cloud & DevOps", level: "AWS, Docker, Kubernetes"),
    (name: "Databases", level: "PostgreSQL, Redis, SQL Automation"),
  ),
  experience: (
    (
      period: "2024 - Present",
      company: "TechScale Solutions GmbH",
      role: "Lead Backend Engineer",
      bullets: (
        "Redesigned core transaction processing engine for 2.5M+ active monthly users, cutting p99 API latency by 42%.",
        "Migrated monolithic application to AWS EKS containerized microservices.",
      )
    ),
  ),
  education: (
    (
      period: "2018 - 2020",
      institution: "Technical University of Berlin",
      degree: "M.Sc. in Computer Science",
    ),
  ),
  languages: (
    (name: "English", level: "Native / C2"),
    (name: "German", level: "Professional Working (C1)"),
  )
)
