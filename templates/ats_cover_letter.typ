// Typst Cover Letter Template supporting dual compilation:
// 1. variant: "design" (Warm gold accents #B48A3C, matching CV design, header styling)
// 2. variant: "simple" (Unadorned minimal plain text for portal uploads)

#let cover-letter(
  variant: "design", // "design" or "simple"
  name: "Alex Mercer",
  address: "Hauptstraße 42, 10115 Berlin",
  phone: "+49 170 123 4567",
  email: "alex.mercer@example.com",
  recipient-name: "Acme Corporation",
  recipient-team: "Attn: Engineering Hiring Team",
  location-date: "Berlin, 04.08.2026",
  subject: "Application for Senior Software Engineer (m/f/d)",
  salutation: "Dear Hiring Team,",
  bullets: (),
  closing: "Best regards,",
  body
) = [
  #set page(
    paper: "a4",
    margin: (x: 2cm, top: 2.2cm, bottom: 2.2cm),
  )
  
  #set text(
    font: ("Arial", "Helvetica", "Helvetica Neue"),
    size: 10pt,
    fill: rgb("#222222"),
    spacing: 120%,
  )
  
  #set par(
    justify: false,
    leading: 0.7em,
  )

  #let accent-color = if variant == "design" { rgb("#B48A3C") } else { rgb("#222222") }

  // Header Block: Left Sender, Right Recipient & Date
  #grid(
    columns: (1fr, 1fr),
    [
      #text(weight: "bold", size: 11pt, fill: accent-color)[#name] \
      #address \
      #phone \
      #link("mailto:" + email)[#email]
    ],
    align(right)[
      #text(weight: "bold")[#recipient-name] \
      #recipient-team \
      #v(8pt)
      #location-date
    ]
  )

  #v(16pt)
  #if variant == "design" [
    #line(length: 100%, stroke: 0.75pt + accent-color)
    #v(12pt)
  ] else [
    #v(8pt)
  ]

  // Subject Line
  #text(size: 12pt, weight: "bold", fill: if variant == "design" { accent-color } else { rgb("#111111") })[#subject]

  #v(14pt)

  // Salutation
  #salutation

  #v(8pt)

  // Body content
  #body

  // Bullets section with bold highlight headers if provided
  #if bullets.len() > 0 [
    #v(8pt)
    #text(weight: "bold", fill: if variant == "design" { accent-color } else { rgb("#111111") })[Why me?]
    #v(4pt)
    #for item in bullets [
      • *#item.title*: #item.text \ #v(4pt)
    ]
  ]

  #v(16pt)

  // Closing & Signature
  #closing \
  #v(12pt)
  #text(weight: "bold", size: 10.5pt, fill: accent-color)[#name]
]
