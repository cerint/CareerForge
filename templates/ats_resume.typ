// ATS Resume Template in Typst (100% ATS Parser Friendly)
// Single-column, clean sans-serif typography, parameter-driven layout.

#let ats-resume(
  name: "Alex Mercer",
  title: "Software Engineer & Data Specialist",
  email: "alex.mercer@example.com",
  phone: "+49 170 123 4567",
  location: "Berlin, Germany",
  linkedin: "linkedin.com/in/alexmercer",
  github: "github.com/alexmercer",
  website: "alexmercer.dev",
  summary: [],
  skills: (),
  experience: (),
  projects: (),
  education: (),
  languages: (),
  body
) = [
  #set page(
    paper: "a4",
    margin: (x: 1.5cm, top: 1.5cm, bottom: 1.5cm),
  )
  
  #set text(
    font: ("Arial", "Helvetica", "Helvetica Neue"),
    size: 10pt,
    fill: rgb("#111111"),
    spacing: 120%,
  )
  
  #set par(
    justify: false,
    leading: 0.65em,
  )

  // Header Block
  #align(center)[
    #text(size: 18pt, weight: "bold")[#name] \
    #v(-2pt)
    #text(size: 11pt, weight: "medium", fill: rgb("#333333"))[#title] \
    #v(2pt)
    #text(size: 9pt)[
      #location | #email | #phone \
      #if linkedin != "" [LinkedIn: #linkedin | ]
      #if github != "" [GitHub: #github | ]
      #if website != "" [Portfolio: #website]
    ]
  ]

  #v(8pt)
  #line(length: 100%, stroke: 0.75pt + rgb("#B48A3C"))
  #v(4pt)

  // Section Heading Helper
  #let section-header(title-text) = [
    #v(6pt)
    #text(size: 11pt, weight: "bold", fill: rgb("#B48A3C"))[#upper(title-text)]
    #v(-4pt)
    #line(length: 100%, stroke: 0.5pt + rgb("#888888"))
    #v(2pt)
  ]

  // Summary Section
  #if summary != [] [
    #section-header("Executive Summary")
    #summary
  ]

  // Technical Skills Section
  #if skills.len() > 0 [
    #section-header("Technical Skills")
    #for category in skills [
      *#category.name:* #category.items.join(", ") \
    ]
  ]

  // Work Experience Section
  #if experience.len() > 0 [
    #section-header("Professional Experience")
    #for exp in experience [
      #grid(
        columns: (1fr, auto),
        text(weight: "bold", size: 10.5pt)[#exp.role -- #exp.company],
        text(style: "italic", size: 9pt)[#exp.period],
      )
      #if exp.keys().contains("location") and exp.location != "" [
        #v(-4pt)
        #text(style: "italic", size: 9pt, fill: rgb("#555555"))[#exp.location] \
      ]
      #v(2pt)
      #for item in exp.bullets [
        - #item
      ]
      #v(4pt)
    ]
  ]

  // Education Section
  #if education.len() > 0 [
    #section-header("Education & Certifications")
    #for edu in education [
      #grid(
        columns: (1fr, auto),
        text(weight: "bold")[#edu.degree],
        text(style: "italic", size: 9pt)[#edu.period],
      )
      #text(style: "italic", size: 9pt)[#edu.institution]
      #v(2pt)
    ]
  ]

  // Languages Section
  #if languages.len() > 0 [
    #section-header("Languages")
    #for lang in languages [
      *#lang.name:* #lang.level #h(12pt)
    ]
  ]

  #body
]

// Instantiation with sample open-source data
#show: ats-resume.with(
  name: "Alex Mercer",
  title: "Software Engineer & Data Specialist",
  email: "alex.mercer@example.com",
  phone: "+49 170 123 4567",
  location: "Berlin, Germany",
  summary: [
    Results-driven Software Engineer and Data Specialist with experience designing, scaling, and maintaining high-performance distributed systems, Python microservices, and interactive analytics dashboards.
  ],
  skills: (
    (name: "Languages", items: ("Python", "Go", "TypeScript", "SQL", "Bash")),
    (name: "Cloud & DevOps", items: ("AWS", "Docker", "Kubernetes", "Terraform", "GitHub Actions")),
    (name: "Databases", items: ("PostgreSQL", "Redis", "MongoDB", "Elasticsearch")),
  ),
  experience: (
    (
      role: "Lead Backend Engineer",
      company: "TechScale Solutions GmbH",
      location: "Berlin, Germany",
      period: "2024 - Present",
      bullets: (
        "Redesigned core transaction processing engine for 2.5M+ active monthly users, cutting p99 API latency by 42%.",
        "Migrated monolithic application to AWS EKS containerized microservices, reducing cloud infrastructure spend by €85,000/year.",
      )
    ),
  ),
  education: (
    (
      degree: "M.Sc. in Computer Science",
      institution: "Technical University of Berlin",
      period: "2018 - 2020",
    ),
  ),
  languages: (
    (name: "English", level: "Native / C2"),
    (name: "German", level: "Professional Working (C1)"),
  )
)
