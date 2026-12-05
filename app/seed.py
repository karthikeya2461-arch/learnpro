"""Seed the database with a demo teacher, a demo student, and a professional course catalog.

Run:  python -m app.seed
Safe to run twice: it does nothing if the demo teacher already exists.
"""
from werkzeug.security import generate_password_hash
from . import create_app, db
from .models import User, Course, Lesson, QuizQuestion

TEACHER_EMAIL = 'demo.teacher@learnpro.dev'
STUDENT_EMAIL = 'demo.student@learnpro.dev'
PASSWORD = 'demo1234'

COURSES = [
    {
        'title': 'Python for Data Science', 'category': 'Data Science', 'level': 'Undergraduate',
        'color': '#2563eb', 'icon': '🐍', 'duration_hours': 24,
        'summary': 'From Python fundamentals to real data analysis with pandas and visualization.',
        'description': '<p>This undergraduate-level course takes you from core Python programming to practical data science. You will work with real datasets, clean messy data, and communicate findings visually — the exact workflow used in industry.</p><h3>What you will learn</h3><ul><li>Python data structures, functions and modules</li><li>Data wrangling with pandas DataFrames</li><li>Exploratory data analysis and visualization</li><li>How to structure a reproducible analysis project</li></ul><h3>Who it is for</h3><p>Students and professionals with basic computer literacy who want a rigorous entry into data science.</p>',
        'lessons': [
            ('Python Essentials for Data Work', '<p>Data science in Python rests on a small set of language features used very heavily. Lists and dictionaries hold your raw records, list comprehensions transform them, and functions let you reuse cleaning logic across datasets.</p><h3>The core toolkit</h3><ul><li><strong>Lists</strong> store ordered sequences of values: <code>temps = [21.5, 22.1, 19.8]</code></li><li><strong>Dictionaries</strong> store labelled records: <code>{"city": "Pune", "rain_mm": 42}</code></li><li><strong>List comprehensions</strong> map or filter data in one readable line.</li><li><strong>Functions</strong> turn repeated steps into named, testable units.</li></ul><p>Practice reading data from a CSV with the standard <code>csv</code> module before reaching for libraries — it builds intuition about rows, types and missing values.</p>'),
            ('Wrangling Data with pandas', '<p>pandas gives you the DataFrame: a table where columns have names and data types. Almost every analysis begins with <code>pd.read_csv()</code> followed by inspection: <code>df.head()</code>, <code>df.info()</code>, and <code>df.describe()</code>.</p><h3>The cleaning routine</h3><ul><li>Check for missing values with <code>df.isna().sum()</code></li><li>Convert text columns to proper types (dates, numbers)</li><li>Remove duplicates with <code>df.drop_duplicates()</code></li><li>Standardize categories (e.g. "NY", "New York")</li></ul><p>Filtering and grouping are your workhorses: <code>df[df.revenue > 1000]</code> selects rows, and <code>df.groupby("region").revenue.sum()</code> aggregates them. Chain operations to keep code short and readable.</p>'),
            ('Exploratory Data Analysis', '<p>Exploratory data analysis (EDA) is the structured curiosity phase: you summarize, visualize and question the data before modelling anything.</p><h3>Questions to ask of every dataset</h3><ul><li>What is the distribution of each key variable?</li><li>Are there outliers, and are they errors or signal?</li><li>Which variables move together (correlation)?</li><li>Does the pattern change across segments?</li></ul><p>Use histograms for distributions, scatter plots for relationships, and box plots for comparing groups. Document surprising observations as you go — they often become the headline of your final report.</p>'),
            ('Communicating Results', '<p>An analysis only matters if others can understand and trust it. A good report follows the arc: question → data → method → findings → recommendation.</p><h3>Principles of effective charts</h3><ul><li>Choose the chart for the message: trends over time → line chart; comparisons → bars</li><li>Label axes with units and give every chart a takeaway title</li><li>Avoid 3D effects and unnecessary color</li><li>State limitations honestly, including missing data and bias</li></ul><p>Finish with a reproducible notebook or script so another person can rerun your work end to end.</p>'),
        ],
        'questions': [
            ('Which pandas method summarizes numeric columns with count, mean and standard deviation?', ['df.describe()', 'df.head()', 'df.dtypes()', 'df.sample()'], 0),
            ('What does df.groupby("region").revenue.sum() compute?', ['The total revenue per region', 'The number of regions', 'The mean region size', 'The first revenue row'], 0),
            ('Which chart is usually best for showing a trend over time?', ['Pie chart', 'Line chart', '3D bar chart', 'Word cloud'], 1),
            ('What is a list comprehension used for?', ['Storing labelled records', 'Transforming or filtering a list in one expression', 'Reading CSV files', 'Connecting to a database'], 1),
        ],
    },
    {
        'title': 'Full-Stack Web Development', 'category': 'Technology', 'level': 'Diploma',
        'color': '#7c3aed', 'icon': '🌐', 'duration_hours': 32,
        'summary': 'Build complete websites: HTML/CSS, JavaScript, backend APIs and databases.',
        'description': '<p>This diploma program walks through the full stack of a modern web application. You will build responsive pages, add interactivity, design a REST API and persist data — ending with a deployable project.</p><h3>Modules</h3><ul><li>Semantic HTML and modern CSS</li><li>JavaScript and DOM programming</li><li>Backend development and REST APIs</li><li>Databases, SQL and deployment</li></ul>',
        'lessons': [
            ('HTML & CSS Foundations', '<p>HTML gives a page its structure; CSS gives it presentation. Semantic elements like <code>&lt;header&gt;</code>, <code>&lt;main&gt;</code> and <code>&lt;article&gt;</code> improve accessibility and SEO compared with generic <code>&lt;div&gt;</code> soup.</p><h3>Modern layout</h3><ul><li><strong>Flexbox</strong> for one-dimensional rows and columns</li><li><strong>CSS Grid</strong> for two-dimensional page layouts</li><li><strong>Media queries</strong> for responsive breakpoints</li><li><strong>Custom properties</strong> (<code>--brand-color</code>) for consistent theming</li></ul><p>Start mobile-first: design the narrow layout, then enhance for larger screens.</p>'),
            ('JavaScript & the DOM', '<p>JavaScript makes pages interactive. The DOM represents the document as a tree you can query and modify: <code>document.querySelector()</code>, event listeners, and dynamic content updates.</p><h3>Key concepts</h3><ul><li>Variables with <code>let</code> / <code>const</code>, arrow functions, template strings</li><li>Events: <code>button.addEventListener("click", handler)</code></li><li>Asynchronous work with <code>fetch()</code> and <code>async/await</code></li><li>JSON as the data format of web APIs</li></ul><p>Build small: a to-do list or quiz widget teaches 80% of everyday DOM skills.</p>'),
            ('Backend APIs', '<p>The backend enforces rules the browser cannot: authentication, validation, permissions and data storage. A REST API exposes resources (courses, users) through URLs and HTTP methods (GET, POST, PUT, DELETE).</p><h3>Design checklist</h3><ul><li>Validate every input on the server, never trust the client</li><li>Hash passwords; never store them in plain text</li><li>Return correct status codes (200, 201, 400, 403, 404)</li><li>Protect against CSRF and SQL injection</li></ul><p>This very website — LearnPro — is a Flask backend application using all of these principles.</p>'),
            ('Databases & Deployment', '<p>Relational databases store structured data in tables linked by foreign keys. SQL lets you query them: <code>SELECT name FROM users WHERE role = \'student\'</code>.</p><h3>From laptop to internet</h3><ul><li>Use environment variables for secrets and database URLs</li><li>Run a production server (e.g. gunicorn) instead of the dev server</li><li>Migrate schema changes carefully as data grows</li><li>Back up the database and monitor errors</li></ul><p>Ship early with a small feature set, then iterate based on real user feedback.</p>'),
        ],
        'questions': [
            ('Which CSS system is designed for two-dimensional layouts?', ['Floats', 'CSS Grid', 'z-index', 'Tables'], 1),
            ('Where must user input always be validated?', ['Only in the browser', 'On the server', 'In CSS', 'In the URL'], 1),
            ('What does SQL SELECT do?', ['Deletes rows', 'Queries data from tables', 'Creates a database user', 'Encrypts passwords'], 1),
            ('Which HTTP method is typically used to create a new resource?', ['GET', 'POST', 'HEAD', 'OPTIONS'], 1),
        ],
    },
    {
        'title': 'Machine Learning & AI', 'category': 'Data Science', 'level': 'Postgraduate',
        'color': '#0891b2', 'icon': '🤖', 'duration_hours': 28,
        'summary': 'Supervised learning, model evaluation and modern AI systems — with the math that matters.',
        'description': '<p>A postgraduate introduction to machine learning: how models learn from data, how to evaluate them honestly, and where modern AI fits. Emphasis on intuition plus the mathematics you actually need.</p><h3>Prerequisites</h3><p>Comfort with Python and basic statistics.</p>',
        'lessons': [
            ('How Machines Learn', '<p>Supervised learning fits a function from inputs to labelled outputs. A model has parameters; training adjusts them to minimize a loss function measured on examples.</p><h3>The essential vocabulary</h3><ul><li><strong>Features</strong>: the inputs (e.g. house size, location)</li><li><strong>Labels</strong>: the known answers (e.g. sale price)</li><li><strong>Loss</strong>: a number describing how wrong the model is</li><li><strong>Gradient descent</strong>: repeatedly nudging parameters downhill on the loss</li></ul><p>Linear regression and logistic regression are the foundation — understand them deeply before chasing complex architectures.</p>'),
            ('Evaluation & Overfitting', '<p>A model that memorizes its training data fails on new data — this is overfitting. Always evaluate on data the model never saw during training.</p><h3>Good practice</h3><ul><li>Split data into training, validation and test sets</li><li>Use cross-validation for small datasets</li><li>Match the metric to the problem: accuracy can mislead on imbalanced classes; consider precision/recall</li><li>Compare against a simple baseline first</li></ul><p>Regularization (L1/L2), early stopping and more data are standard remedies for overfitting.</p>'),
            ('Neural Networks & Modern AI', '<p>Neural networks stack layers of simple units with nonlinear activations, letting them learn hierarchical features. Deep learning powers image recognition, translation and large language models.</p><h3>Key ideas</h3><ul><li>Backpropagation computes gradients through the layers</li><li>Convolutional networks exploit spatial structure; transformers exploit attention</li><li>Pretrained models can be fine-tuned for your task, saving enormous compute</li></ul><p>Always weigh ethical dimensions: bias in training data, transparency, and responsible deployment.</p>'),
        ],
        'questions': [
            ('What is overfitting?', ['A model that performs well on training data but poorly on new data', 'A model with too few parameters', 'Training without labels', 'Using a test set'], 0),
            ('Why keep a separate test set?', ['To speed up training', 'To measure generalization on unseen data', 'To increase model size', 'To clean the data'], 1),
            ('Which algorithm iteratively adjusts parameters to reduce loss?', ['k-means', 'Gradient descent', 'Random shuffling', 'Principal component analysis'], 1),
            ('For imbalanced classes, which is usually safer than plain accuracy?', ['Loss on the training set', 'Precision and recall', 'Number of features', 'File size of the model'], 1),
        ],
    },
    {
        'title': 'Project Management Professional', 'category': 'Business', 'level': 'Certificate',
        'color': '#d97706', 'icon': '💼', 'duration_hours': 20,
        'summary': 'Plan, execute and deliver projects on time: scope, risk, Agile and stakeholder management.',
        'description': '<p>A professional certificate covering the core of project management used in industry and PMP-style exams. Learn to define scope, build realistic schedules, manage risk and lead teams through delivery.</p>',
        'lessons': [
            ('Initiation & Scope', '<p>Every successful project starts with clarity: why are we doing this, for whom, and what is explicitly out of scope?</p><h3>Core artifacts</h3><ul><li><strong>Project charter</strong>: authorizes the project and names the manager</li><li><strong>Stakeholder register</strong>: who is affected and what they need</li><li><strong>Scope statement</strong> and <strong>WBS</strong>: breaking deliverables into manageable work packages</li></ul><p>Scope creep — uncontrolled additions — is the classic project killer. Manage changes formally.</p>'),
            ('Scheduling, Budget & Risk', '<p>Estimate each work package, sequence dependencies, and identify the critical path: the chain of tasks that determines the shortest possible duration.</p><h3>Risk management cycle</h3><ul><li>Identify risks in a register</li><li>Assess probability × impact</li><li>Plan responses: avoid, mitigate, transfer or accept</li><li>Monitor throughout the project</li></ul><p>Add contingency buffers for known risks, and management reserves for unknowns.</p>'),
            ('Agile Delivery', '<p>Agile methods deliver in short iterations, welcoming changing requirements. Scrum is the most common framework.</p><h3>Scrum essentials</h3><ul><li><strong>Product backlog</strong>: a prioritized list of work</li><li><strong>Sprints</strong>: fixed 1–4 week iterations producing a usable increment</li><li><strong>Ceremonies</strong>: planning, daily stand-up, review, retrospective</li><li><strong>Roles</strong>: Product Owner, Scrum Master, Developers</li></ul><p>Choose predictive (waterfall) or agile approaches based on requirement stability, not fashion.</p>'),
        ],
        'questions': [
            ('What does a Work Breakdown Structure do?', ['Lists project risks', 'Breaks deliverables into manageable work packages', 'Assigns salaries', 'Replaces the schedule'], 1),
            ('The critical path is…', ['The most expensive tasks', 'The sequence determining the shortest project duration', 'The list of stakeholders', 'A risk response'], 1),
            ('In Scrum, what is a sprint?', ['A fixed-length iteration producing a usable increment', 'An annual budget review', 'A type of contract', 'A performance appraisal'], 0),
            ('Which is NOT a standard risk response?', ['Avoid', 'Mitigate', 'Transfer', 'Ignore permanently'], 3),
        ],
    },
    {
        'title': 'Financial Accounting & Analysis', 'category': 'Finance', 'level': 'Undergraduate',
        'color': '#059669', 'icon': '📊', 'duration_hours': 22,
        'summary': 'Read financial statements with confidence: the accounting equation, ratios and cash flow.',
        'description': '<p>Understand the language of business. This course explains the three financial statements, double-entry bookkeeping, and the ratio analysis investors and managers use to judge performance.</p>',
        'lessons': [
            ('The Accounting Equation & Double Entry', '<p>All accounting rests on one identity: <strong>Assets = Liabilities + Equity</strong>. Every transaction keeps it balanced, which is why every entry has two sides (debit and credit).</p><h3>Examples</h3><ul><li>Owner invests ₹100,000 cash → Assets +100,000, Equity +100,000</li><li>Buy equipment on credit → Assets increase, Liabilities increase</li><li>Earn service revenue → Assets increase, Equity (retained earnings) increases</li></ul><p>Accrual accounting records revenue when earned and expenses when incurred — not when cash moves.</p>'),
            ('The Three Financial Statements', '<p>The income statement shows performance over a period (revenue − expenses = net income). The balance sheet shows position at a point in time. The cash flow statement reconciles profit to actual cash movement.</p><h3>Why cash flow differs from profit</h3><ul><li>Depreciation reduces profit but uses no cash</li><li>Sales on credit raise profit before cash arrives</li><li>Loan principal repayments reduce cash but are not expenses</li></ul><p>Profitable companies can still fail from cash shortages — watch operating cash flow.</p>'),
            ('Ratio Analysis', '<p>Ratios turn statements into comparable signals about a business.</p><h3>The big four groups</h3><ul><li><strong>Liquidity</strong>: current ratio = current assets ÷ current liabilities</li><li><strong>Profitability</strong>: net margin = net income ÷ revenue; ROE = net income ÷ equity</li><li><strong>Leverage</strong>: debt-to-equity</li><li><strong>Efficiency</strong>: inventory and receivables turnover</li></ul><p>Compare ratios against the same company over time and against industry peers — never in isolation.</p>'),
        ],
        'questions': [
            ('The accounting equation is…', ['Assets = Liabilities + Equity', 'Revenue − Expenses = Assets', 'Cash = Profit', 'Equity = Assets + Liabilities'], 0),
            ('Which statement shows position at a single point in time?', ['Income statement', 'Balance sheet', 'Cash flow statement', 'Budget'], 1),
            ('Depreciation…', ['Increases cash', 'Reduces profit without using cash', 'Is a financing activity', 'Only affects the balance sheet'], 1),
            ('Current ratio measures…', ['Liquidity', 'Leverage', 'Efficiency', 'Market value'], 0),
        ],
    },
    {
        'title': 'Digital Marketing Strategy', 'category': 'Marketing', 'level': 'Certificate',
        'color': '#db2777', 'icon': '📈', 'duration_hours': 16,
        'summary': 'SEO, content, social and paid campaigns — tied together with analytics that prove ROI.',
        'description': '<p>A practical professional certificate in digital marketing. Learn how channels fit into a coherent strategy, how to create content that ranks and converts, and how to measure what actually works.</p>',
        'lessons': [
            ('Strategy & the Marketing Funnel', '<p>Digital channels are tactics; strategy is choosing who to serve and what to say. Map activity to the funnel: awareness → consideration → conversion → retention.</p><h3>Channel fit</h3><ul><li><strong>SEO/content</strong>: compounding long-term awareness</li><li><strong>Paid search/social</strong>: fast, controllable traffic with clear cost per acquisition</li><li><strong>Email</strong>: retention and repeat purchases</li><li><strong>Social organic</strong>: community and brand voice</li></ul><p>Set SMART goals (specific, measurable, achievable, relevant, time-bound) before spending anything.</p>'),
            ('SEO & Content Marketing', '<p>Search engine optimization makes your pages discoverable. Modern SEO starts with search intent: what problem is the searcher trying to solve?</p><h3>On-page essentials</h3><ul><li>One clear topic per page, matching intent</li><li>Descriptive titles, headings and internal links</li><li>Fast, mobile-friendly pages</li><li>Genuinely useful, original content</li></ul><p>Content marketing earns trust by teaching before selling: guides, case studies and tools that your audience would bookmark.</p>'),
            ('Paid Campaigns & Analytics', '<p>Paid media buys attention; analytics tells you whether it was worth it. Define conversions first — purchases, sign-ups, leads — then track them end to end.</p><h3>Metrics that matter</h3><ul><li><strong>CPA</strong>: cost per acquisition</li><li><strong>ROAS</strong>: revenue ÷ ad spend</li><li><strong>Conversion rate</strong>: conversions ÷ visitors</li><li><strong>LTV</strong>: customer lifetime value, which caps a sustainable CPA</li></ul><p>Run small A/B tests on headlines, offers and landing pages; let data, not opinions, decide.</p>'),
        ],
        'questions': [
            ('Which channel primarily supports retention?', ['Email marketing', 'Billboard ads', 'Cold calling', 'Print flyers'], 0),
            ('SEO should start with…', ['Buying backlinks', 'Understanding search intent', 'Repeating keywords', 'Hiding text'], 1),
            ('ROAS stands for…', ['Return on ad spend', 'Rate of annual sales', 'Reach of all subscribers', 'Revenue on account statements'], 0),
            ('What does CPA measure?', ['Clicks per ad', 'Cost per acquisition', 'Content per article', 'Customers per annum'], 1),
        ],
    },
]


def seed():
    app = create_app()
    with app.app_context():
        if User.query.filter_by(email=TEACHER_EMAIL).first():
            print('Database already seeded — nothing to do.')
            return
        teacher = User(name='Dr. Priya Sharma', email=TEACHER_EMAIL, role='teacher',
                       password_hash=generate_password_hash(PASSWORD),
                       bio='Professor of Professional Studies and lead instructor at LearnPro.')
        student = User(name='Demo Student', email=STUDENT_EMAIL, role='student',
                       password_hash=generate_password_hash(PASSWORD))
        db.session.add_all([teacher, student])
        db.session.flush()
        for spec in COURSES:
            slug = spec['title'].lower().replace(' ', '-').replace('&', 'and')
            slug = ''.join(c for c in slug if c.isalnum() or c == '-')
            course = Course(title=spec['title'], slug=slug, category=spec['category'],
                            level=spec['level'], summary=spec['summary'],
                            description=spec['description'], color=spec['color'],
                            icon=spec['icon'], duration_hours=spec['duration_hours'],
                            teacher_id=teacher.id)
            db.session.add(course)
            db.session.flush()
            for i, (ltitle, content) in enumerate(spec['lessons'], start=1):
                db.session.add(Lesson(course_id=course.id, position=i, title=ltitle,
                                      content=content, duration_min=20))
            for (text, options, correct) in spec['questions']:
                q = QuizQuestion(course_id=course.id, text=text, correct_index=correct)
                q.options = options
                db.session.add(q)
        db.session.commit()
        total_lessons = Lesson.query.count()
        total_questions = QuizQuestion.query.count()
        print(f'Seeded {len(COURSES)} courses, {total_lessons} lessons, {total_questions} quiz questions.')
        print(f'Demo teacher: {TEACHER_EMAIL} / {PASSWORD}')
        print(f'Demo student: {STUDENT_EMAIL} / {PASSWORD}')


if __name__ == '__main__':
    seed()
