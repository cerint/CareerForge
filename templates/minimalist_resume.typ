// Minimalist Executive Resume Template in Typst
// Clean monochrome typography, generous whitespace, elegant hierarchy.

#let minimalist-resume(
  name: "Alex Mercer",
  title: "Software Engineer & Data Specialist",
  email: "alex.mercer@example.com",
  phone: "+49 170 123 4567",
  location: "Berlin, Germany",
  summary: [],
  skills: (),
  experience: (),
  education: (),
  languages: (),
  body
) = [
  #set page(
    paper: "a4",
    margin: (x: 2cm, top: 2cm, bottom: 2cm),
  )
  
  #set text(
    font: ("Arial", "Helvetica Neue", "Helvetica"),
    size: 9.5pt,
    fill: rgb("#1A1A1A"),
    spacing: 125%,
  )
  
  #set par(
    justify: false,
    leading: 0.7em,
  )

  // Header
  #align(left)[
    #text(size: 20pt, weight: "bold", tracking: 0.5pt)[#name] \
    #v(2pt)
    #text(size: 10pt, fill: rgb("#555555"))[#title] \
    #v(4pt)
    #text(size: 8.5pt, fill: rgb("#777777"))[
      #location #h(8pt) | #h(8pt) #phone #h(8pt) | #h(8pt) #email
    ]
  ]

  #v(10pt)
  #line(length: 100%, stroke: 0.5pt + rgb("#DDDDDD"))
  #v(10pt)

  // Helper
  #let section-title(text-val) = [
    #v(8pt)
    #text(size: 10pt, weight: "bold", tracking: 1pt)[#upper(text-val)]
    #v(2pt)
    #line(length: 100%, stroke: 0.4pt + rgb("#1A1A1A"))
    #v(6pt)
  ]

  // Summary
  #if summary != [] [
    #section-title("Profile")
    #summary
    #v(6pt)
  ]

  // Experience
  #if experience.len() > 0 [
    #section-title("Experience")
    #for exp in experience [
      #grid(
        columns: (1fr, auto),
        text(weight: "bold")[#exp.role #if exp.company != "" [-- #exp.company]],
        text(style: "italic", size: 8.5pt, fill: rgb("#666666"))[#exp.period],
      )
      #v(2pt)
      #for item in exp.bullets [
        • #item \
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
        text(weight: "bold")[#edu.degree],
        text(style: "italic", size: 8.5pt, fill: rgb("#666666"))[#edu.period],
      )
      #text(style: "italic", size: 8.5pt, fill: rgb("#555555"))[#edu.institution] \
      #v(4pt)
    ]
  ]

  // Skills & Languages
  #if skills.len() > 0 or languages.len() > 0 [
    #section-title("Skills & Languages")
    #if skills.len() > 0 [
      *Technical Skills:* #skills.map(s => s.name).join(", ") \
    ]
    #if languages.len() > 0 [
      *Languages:* #languages.map(l => [#l.name (#l.level)]).join(" | ")
    ]
  ]

  #body
]

// Instantiation with generic sample data
#show: minimalist-resume.with(
  name: "Alex Mercer",
  title: "Software Engineer & Data Specialist",
  email: "alex.mercer@example.com",
  phone: "+49 170 123 4567",
  location: "Berlin, Germany",
  summary: [
    Results-driven Software Engineer and Data Specialist with experience in Python systems, cloud infrastructure, and data analytics.
  ],
  skills: (
    (name: "Python", level: "Advanced"),
    (name: "SQL", level: "Advanced"),
    (name: "AWS", level: "Intermediate"),
  ),
  experience: (
    (
      role: "Lead Backend Engineer",
      company: "TechScale Solutions GmbH",
      period: "2024 - Present",
      bullets: (
        "Redesigned core transaction processing engine cutting API latency by 42%.",
      )
    ),
  ),
  education: (
    (
      degree: "M.Sc. Computer Science",
      institution: "Technical University of Berlin",
      period: "2018 - 2020",
    ),
  ),
  languages: (
    (name: "English", level: "Native / C2"),
    (name: "German", level: "Professional Working (C1)"),
  )
)
