from .db import *
from sqlalchemy import select
# App-defined study units, paraphrased from the official 2027 DA/GA outlines.
OUTLINE={
'Probability and Statistics': [('counting','Counting and probability foundations','Counting, events, sample spaces, independence'),('bayes','Conditional probability','Joint and marginal probability; Bayes rule'),('random','Random variables and distributions','Expectation, variance, discrete and continuous distributions, CDF and conditional density'),('stats','Descriptive and inferential statistics','Summary statistics, covariance, correlation, CLT, confidence intervals and hypothesis tests')],
'Linear Algebra':[('vectors','Vector spaces','Subspaces, independence, spans'),('matrix','Matrices and linear systems','Matrix types, quadratic forms, elimination, rank and nullity'),('eigen','Eigenvalues and decompositions','Determinants, projections, LU and SVD')],
'Calculus and Optimization':[('limits','Single-variable calculus','Limits, continuity, derivatives, Taylor expansion'),('opt','Single-variable optimization','Stationary points, extrema')],
'Programming, Data Structures and Algorithms':[('python','Python programming','Core Python'),('structures','Data structures','Stacks, queues, lists, trees, hash tables'),('sort','Searching and sorting','Linear/binary search, elementary sorts, merge and quick sort'),('graphs','Graph algorithms','Graph theory, traversal, shortest paths')],
'Database Management and Warehousing':[('rel','Relational databases','ER, algebra, tuple calculus, SQL, constraints, normalization'),('warehouse','Storage and warehousing','Files, indexes, types, transformations, multidimensional modeling, hierarchies, measures')],
'Machine Learning':[('reg','Regression and classification','Linear, multiple, ridge and logistic regression'),('classify','Classification models','Neighbors, naive Bayes, LDA, SVM, decision trees'),('validation','Model evaluation','Bias/variance, leave-one-out and k-fold validation'),('nn','Neural networks','MLP and feed-forward networks'),('cluster','Unsupervised learning','K-means, medoids, hierarchical clustering, linkage, PCA')],
'Artificial Intelligence':[('search','AI search','Uninformed, informed and adversarial search'),('logic','Logic','Propositional and predicate logic'),('uncertainty','Reasoning under uncertainty','Conditional independence, variable elimination, sampling')],
'General Aptitude':[('verbal','Verbal aptitude','Grammar, vocabulary, reading, sequencing'),('quant','Quantitative aptitude','Data interpretation, arithmetic, geometry, statistics and probability'),('analytical','Analytical aptitude','Deduction, induction, analogies, numerical reasoning'),('spatial','Spatial aptitude','Shape transformations and 2D/3D patterns')]}
PREREQS={'bayes':['counting'],'random':['bayes'],'stats':['random'],'matrix':['vectors'],'eigen':['matrix'],'opt':['limits'],'structures':['python'],'sort':['structures'],'graphs':['structures'],'search':['structures'],'uncertainty':['bayes','logic'],'reg':['matrix','limits'],'classify':['reg'],'validation':['reg'],'nn':['reg'],'cluster':['matrix'],'warehouse':['rel']}
def seed(db):
    if db.scalar(select(Subject.id).limit(1)):
        seed_extra(db)
        return
    for i,(subject,topics) in enumerate(OUTLINE.items()):
        sid=str(i+1); db.add(Subject(id=sid,name=subject)); db.flush()
        for tid,name,details in topics: db.add(Topic(id=tid,subject_id=sid,name=name,details=details))
    db.flush()
    for topic,pre in PREREQS.items():
        for p in pre: db.add(Prerequisite(topic_id=topic,prerequisite_id=p))
    from .questions import bank
    for tid,q in bank(): db.add(Question(user_id=None,topic_id=tid,data=q))
    db.commit()

    seed_extra(db)

def seed_extra(db):
    from .curriculum import extra_bank
    existing={(q.topic_id,q.data["prompt"]) for q in db.scalars(select(Question).where(Question.user_id.is_(None)))}
    for tid,q in extra_bank():
        if (tid,q["prompt"]) not in existing:
            db.add(Question(user_id=None,topic_id=tid,data=q));existing.add((tid,q["prompt"]))
    db.commit()
