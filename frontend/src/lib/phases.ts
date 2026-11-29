// Honest progress messages: what the backend actually does, in order (see the API docs).

export const ANALYSIS_PHASES = [
  "Reading the job description",
  "Finding the skills, qualifications and duties it asks for",
  "Searching your profile for evidence of each one",
  "Comparing requirements with your evidence",
];

export const IMPORT_PHASES = [
  "Reading the text from your file",
  "Finding the sections: education, experience, projects, skills",
  "Matching dates and bullet points to each entry",
];

export const EXPORT_PHASES = [
  "Laying out your resume as a PDF and a Word document",
  "Reading the PDF back to check nothing was lost",
];
