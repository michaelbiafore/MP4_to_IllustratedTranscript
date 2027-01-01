# GOAL:  Summarize in detail what you did in order to produce the most recent "illustrated
  transcript". Describe the use of MP4+FasterWhisp and the methods you used to
  incorporate the additional material in the directory I pointed you to. Put this in
  Mandates/Anthropic_Skilljar_Notes.md for your own future use---we are going to try
  and build a more general skill that goes to teh Anthropic Skilljar URL, uses my
  cookies credentials, uses Playwright (or similar) to click "Next" from one segment to
  the next, downloads the text of that page as PDF or HTML (your choice), records the
  video portion of the lesson (preferably as a single MP4, but it's your choice) and
  then proceeds to create a single "formatted transcript" using all available relevant
  material.


  # History
  Look at A:\Packages\_WashRoom\MP4_to_IllustratedTranscript\Mandates\Anthropic_Skilljar_Notes.md. This describes our current workflow, which contains many manual steps: (1) I manually click on "Next" button to advance to the next video segment of the course, (2) I stop the auto-started vide and rewind it to the beginning, (3) I hilight and print as PDF the page on which the video sits because the HTML page contains additional material, text and figures, we will want to examine and if it is new, add it to the portable HTML "formatted transcript" output, (4) I manually record the video into an MP4 (at 2x speed, 1080 res) using "C:\Program Files (x86)\EaseUS\RecExperts\bin\RecExperts.exe", for which I paid for multiple licenses, 4 of which are current. Then I direct Claude Code to use MP4+FasterWhisp on the MP4 and to incorporate the additional (pdf or HTML) material.

  # Goal
  The goal here is to automate as much of that process as possible. As a test, we want to write a skill that, ideally, takes this URL: https://anthropic-partners.skilljar.com/claude-in-amazon-bedrock, for the "Claude with Amazon Bedrock" course, of more specifically a pointer to one module: https://anthropic-partners.skilljar.com/claude-in-amazon-bedrock/276716, which has 11 segments, "Accessing the API" is the first, "Structured data exercise" is last (we skip the Quiz segment at the end, saving that for later). 

  # Approach
  You will probably need to use my credentials: https://anthropic-partners.skilljar.com/claude-in-amazon-bedrock/276716 in the Cookies/ directory. You may need to use FFMPEG (as MP4+FasterWhisp does) and Playwright or some other web page navigation tool.

  # MAndate
  Formulate a detailed plan for creating a new skill that achieves this. If there are tools or credentials that you need, let me know and I will provide them. 