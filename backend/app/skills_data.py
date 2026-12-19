"""Skill library used for normalisation and matching.

Each entry has:
  name      canonical display name
  aliases   spellings detected in text (prefix '=' means case-sensitive, used for
            words that are also ordinary English, e.g. 'React', 'ML')
  implies   broader skills that this one is direct evidence of (Jest -> Testing)
  related   adjacent skills that earn partial credit when the exact skill is absent
"""


def S(name, category, aliases=(), implies=(), related=()):
    return {
        "name": name,
        "category": category,
        "aliases": list(aliases),
        "implies": list(implies),
        "related": list(related),
    }


SKILLS = [
    # ---- Languages
    S("Python", "Languages", ["python", "python3"]),
    S("Java", "Languages", ["java", "core java", "j2ee"], related=["C#", "Kotlin"]),
    S("JavaScript", "Languages", ["javascript", "js", "ecmascript", "es6", "es2015", "vanilla js"]),
    S("TypeScript", "Languages", ["typescript"], implies=["JavaScript"]),
    S("C++", "Languages", ["c++", "cpp"], related=["C", "Rust"]),
    S("C#", "Languages", ["c#", "c sharp", "csharp"], related=["Java"]),
    S("C", "Languages", ["c programming", "c language"]),
    S("Go", "Languages", ["golang", "go language"]),
    S("Rust", "Languages", ["rust"]),
    S("PHP", "Languages", ["php"]),
    S("Ruby", "Languages", ["ruby"]),
    S("Kotlin", "Languages", ["kotlin"], related=["Java"]),
    S("Swift", "Languages", ["swiftui", "swift programming"]),
    S("R", "Languages", ["r programming", "r language", "rstudio"]),
    S("MATLAB", "Languages", ["matlab"]),
    S("Bash", "Languages", ["bash", "shell scripting", "shell script"]),

    # ---- Frontend
    S("HTML", "Frontend", ["html", "html5"]),
    S("CSS", "Frontend", ["css", "css3", "flexbox", "css grid"]),
    S("Sass", "Frontend", ["sass", "scss"], implies=["CSS"]),
    S("Tailwind CSS", "Frontend", ["tailwind", "tailwind css", "tailwindcss"], implies=["CSS"]),
    S("Bootstrap", "Frontend", ["bootstrap"], implies=["CSS"]),
    S("React", "Frontend", ["=React", "react.js", "reactjs", "react js"],
      implies=["JavaScript"], related=["Vue", "Angular", "Svelte"]),
    S("Next.js", "Frontend", ["next.js", "nextjs", "next js"], implies=["React", "JavaScript"]),
    S("Redux", "Frontend", ["redux", "redux toolkit"], implies=["JavaScript"]),
    S("Vue", "Frontend", ["vue", "vue.js", "vuejs"], implies=["JavaScript"],
      related=["React", "Angular", "Svelte"]),
    S("Angular", "Frontend", ["angular", "angularjs", "angular.js"], implies=["TypeScript"],
      related=["React", "Vue"]),
    S("Svelte", "Frontend", ["svelte", "sveltekit"], implies=["JavaScript"], related=["React", "Vue"]),
    S("jQuery", "Frontend", ["jquery"], implies=["JavaScript"]),
    S("Build Tools", "Frontend", ["webpack", "vite", "rollup", "babel"]),
    S("Responsive Design", "Frontend",
      ["responsive design", "responsive layout", "responsive layouts", "responsive web design",
       "responsive interfaces", "mobile-first", "media queries"]),
    S("Accessibility", "Frontend",
      ["accessibility", "a11y", "wcag", "aria", "screen reader", "screen readers"]),
    S("Design Systems", "Frontend",
      ["design system", "design systems", "component library", "component libraries", "storybook"]),

    # ---- Design
    S("Figma", "Design", ["figma"]),
    S("UI/UX", "Design",
      ["ui/ux", "ux design", "ui design", "user experience", "user interface design",
       "wireframing", "prototyping"]),

    # ---- Backend
    S("Node.js", "Backend", ["node.js", "nodejs", "node js"], implies=["JavaScript"]),
    S("Express", "Backend", ["express.js", "expressjs", "express js"], implies=["Node.js"]),
    S("Django", "Backend", ["django"], implies=["Python"], related=["Flask", "FastAPI"]),
    S("Flask", "Backend", ["flask"], implies=["Python"], related=["Django", "FastAPI"]),
    S("FastAPI", "Backend", ["fastapi"], implies=["Python", "REST API"], related=["Flask", "Django"]),
    S("Spring Boot", "Backend", ["spring boot", "spring framework"], implies=["Java"]),
    S(".NET", "Backend", [".net", "asp.net", "dotnet", ".net core"], related=["C#"]),
    S("REST API", "Backend",
      ["rest api", "rest apis", "restful", "restful api", "restful apis", "rest services",
       "rest endpoints", "restful services", "rest api services"]),
    S("GraphQL", "Backend", ["graphql"]),
    S("Microservices", "Backend", ["microservices", "microservice"]),
    S("Authentication", "Backend", ["authentication", "oauth", "jwt", "sso"]),

    # ---- Databases
    S("SQL", "Databases", ["sql", "structured query language"], related=["NoSQL"]),
    S("MySQL", "Databases", ["mysql"], implies=["SQL"]),
    S("PostgreSQL", "Databases", ["postgresql", "postgres"], implies=["SQL"]),
    S("SQLite", "Databases", ["sqlite"], implies=["SQL"]),
    S("SQL Server", "Databases", ["sql server", "mssql", "t-sql"], implies=["SQL"]),
    S("MongoDB", "Databases", ["mongodb", "mongo"], implies=["NoSQL"]),
    S("NoSQL", "Databases", ["nosql"]),
    S("Redis", "Databases", ["redis"]),
    S("Firebase", "Databases", ["firebase", "firestore"]),

    # ---- Cloud & DevOps
    S("AWS", "Cloud & DevOps", ["aws", "amazon web services", "ec2"], related=["Azure", "GCP"]),
    S("Azure", "Cloud & DevOps", ["azure"], related=["AWS", "GCP"]),
    S("GCP", "Cloud & DevOps", ["gcp", "google cloud", "google cloud platform"], related=["AWS", "Azure"]),
    S("Docker", "Cloud & DevOps", ["docker", "dockerfile", "docker-compose", "docker compose"],
      related=["Kubernetes"]),
    S("Kubernetes", "Cloud & DevOps", ["kubernetes", "k8s"], related=["Docker"]),
    S("CI/CD", "Cloud & DevOps",
      ["ci/cd", "cicd", "ci cd", "continuous integration", "continuous delivery",
       "continuous deployment"]),
    S("GitHub Actions", "Cloud & DevOps", ["github actions"], implies=["CI/CD", "GitHub"]),
    S("Jenkins", "Cloud & DevOps", ["jenkins"], implies=["CI/CD"]),
    S("Terraform", "Cloud & DevOps", ["terraform", "infrastructure as code"]),
    S("Linux", "Cloud & DevOps", ["linux", "unix"]),
    S("Nginx", "Cloud & DevOps", ["nginx"]),

    # ---- Tools & practices
    S("Git", "Tools", ["git", "version control"]),
    S("GitHub", "Tools", ["github"], implies=["Git"]),
    S("GitLab", "Tools", ["gitlab"], implies=["Git"]),
    S("Jira", "Tools", ["jira"]),
    S("Code Review", "Practices",
      ["code review", "code reviews", "pull request", "pull requests"]),
    S("Agile", "Practices", ["agile", "scrum", "kanban"]),
    S("System Design", "Practices", ["system design", "software architecture"]),
    S("OOP", "Practices", ["oop", "object-oriented", "object oriented", "object-oriented programming"]),
    S("Data Structures & Algorithms", "Practices", ["data structures", "algorithms", "dsa"]),
    S("Performance Optimization", "Practices",
      ["performance optimization", "performance optimisation", "web performance", "lighthouse",
       "code splitting", "page load time"]),
    S("SEO", "Practices", ["seo", "search engine optimization"]),
    S("Project Management", "Practices", ["project management", "stakeholder management"]),

    # ---- Testing
    S("Testing", "Testing",
      ["testing", "unit testing", "unit tests", "unit test", "integration testing",
       "integration tests", "integration test", "test automation", "automated testing",
       "automated tests", "end-to-end testing", "e2e testing", "e2e tests", "tdd",
       "test-driven development", "qa testing", "quality assurance"]),
    S("Jest", "Testing", ["jest"], implies=["Testing", "JavaScript"]),
    S("Cypress", "Testing", ["cypress"], implies=["Testing"]),
    S("Playwright", "Testing", ["playwright"], implies=["Testing"]),
    S("Selenium", "Testing", ["selenium"], implies=["Testing"]),
    S("Mocha", "Testing", ["mocha"], implies=["Testing", "JavaScript"]),
    S("Vitest", "Testing", ["vitest"], implies=["Testing"]),
    S("Pytest", "Testing", ["pytest"], implies=["Testing", "Python"]),
    S("JUnit", "Testing", ["junit"], implies=["Testing", "Java"]),
    S("Testing Library", "Testing", ["react testing library", "testing library"], implies=["Testing"]),

    # ---- Data & ML
    S("Machine Learning", "Data & ML", ["machine learning", "=ML"], related=["Data Analysis", "Statistics"]),
    S("Deep Learning", "Data & ML", ["deep learning", "neural network", "neural networks"],
      implies=["Machine Learning"]),
    S("NLP", "Data & ML", ["nlp", "natural language processing"], related=["Machine Learning"]),
    S("Computer Vision", "Data & ML", ["computer vision", "image processing"]),
    S("OpenCV", "Data & ML", ["opencv"], implies=["Computer Vision"]),
    S("TensorFlow", "Data & ML", ["tensorflow"], implies=["Deep Learning"]),
    S("PyTorch", "Data & ML", ["pytorch"], implies=["Deep Learning"]),
    S("Keras", "Data & ML", ["keras"], implies=["Deep Learning"]),
    S("scikit-learn", "Data & ML", ["scikit-learn", "sklearn", "scikit learn"], implies=["Machine Learning"]),
    S("Pandas", "Data & ML", ["pandas"], implies=["Data Analysis"]),
    S("NumPy", "Data & ML", ["numpy"]),
    S("Data Analysis", "Data & ML",
      ["data analysis", "data analytics", "exploratory data analysis"], related=["Statistics"]),
    S("Data Visualization", "Data & ML",
      ["data visualization", "data visualisation", "matplotlib", "seaborn", "plotly"]),
    S("Power BI", "Data & ML", ["power bi", "powerbi"], implies=["Data Visualization"]),
    S("Tableau", "Data & ML", ["tableau"], implies=["Data Visualization"]),
    S("Excel", "Data & ML", ["microsoft excel", "ms excel", "advanced excel", "pivot tables", "vlookup"]),
    S("Statistics", "Data & ML", ["statistics", "statistical analysis", "hypothesis testing"]),
    S("Transformers", "Data & ML",
      ["transformers", "bert", "sentence-bert", "sentence transformers", "hugging face", "huggingface"],
      implies=["NLP", "Deep Learning"]),
    S("LLMs", "Data & ML",
      ["llm", "llms", "large language model", "large language models", "langchain",
       "prompt engineering"], implies=["NLP"]),
    S("Generative AI", "Data & ML", ["generative ai", "genai", "gen ai"]),
    S("spaCy", "Data & ML", ["spacy"], implies=["NLP"]),
    S("NLTK", "Data & ML", ["nltk"], implies=["NLP"]),
    S("Apache Spark", "Data & ML", ["apache spark", "pyspark"]),
    S("ETL", "Data & ML", ["etl", "data pipeline", "data pipelines"]),

    # ---- Mobile
    S("Android", "Mobile", ["android", "android studio"]),
    S("iOS", "Mobile", ["ios"]),
    S("React Native", "Mobile", ["react native"], implies=["React", "JavaScript"]),
    S("Flutter", "Mobile", ["flutter"]),
]
