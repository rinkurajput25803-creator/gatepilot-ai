from math import isfinite
from typing import Literal
from pydantic import BaseModel, Field, model_validator
class QuestionData(BaseModel):
    type:Literal['MCQ','MSQ','NAT']
    prompt:str=Field(min_length=5,max_length=4000)
    options:list[str]=Field(default_factory=list,max_length=6)
    answer:int|list[int]|float
    marks:Literal[1,2]=1
    tolerance:float=Field(default=0.001,ge=0,le=100)
    solution:str=Field(min_length=2,max_length=5000)
    difficulty:Literal['easy','medium','hard']='easy'
    source:str='Original sample practice; not PYQ'
    @model_validator(mode='after')
    def valid(self):
        if self.type=='NAT':
            if self.options or not isinstance(self.answer,(int,float)) or not isfinite(self.answer): raise ValueError('Invalid numeric key')
        else:
            keys=[self.answer] if self.type=='MCQ' else self.answer
            if not isinstance(keys,list) or not keys or len(set(self.options))!=len(self.options) or len(self.options)<2 or any(type(k)!=int or not 0<=k<len(self.options) for k in keys) or len(set(keys))!=len(keys): raise ValueError('Invalid option key')
            if self.type=='MCQ' and type(self.answer)!=int: raise ValueError('MCQ needs one index')
        return self

def bank():
    def mc(t,p,o,a,s): return t,QuestionData(type='MCQ',prompt=p,options=o,answer=a,solution=s).model_dump()
    def nat(t,p,a,s): return t,QuestionData(type='NAT',prompt=p,answer=a,solution=s).model_dump()
    def ms(t,p,o,a,s): return t,QuestionData(type='MSQ',prompt=p,options=o,answer=a,solution=s,marks=2).model_dump()
    yield mc('search','Which structure supports breadth-first graph traversal?',['Stack','FIFO queue','Heap','Set only'],1,'BFS expands the earliest enqueued vertex first.')
    yield ms('search','Which properties hold for BFS graph search with a finite graph and visited set?',['Finds minimum-edge paths','Uses a FIFO queue','Always uses constant memory','Requires a heuristic'],[0,1],'FIFO expansion visits vertices by increasing distance; memory depends on graph size.')
    yield nat('search','A complete binary tree has levels 0, 1, 2 and 3. How many nodes does BFS visit?',15,'1+2+4+8=15.')
    yield mc('counting','How many ways can 3 distinct books be ordered?',['3','6','9','27'],1,'There are 3! = 6 permutations.')
    yield nat('bayes','A fair die is rolled. Given that the outcome is even, what is the probability it is 6?',1/3,'The conditional sample space is {2,4,6}.')
    yield nat('random','What is the variance of a Bernoulli random variable with p=0.5?',0.25,'p(1-p)=0.25.')
    yield nat('stats','Find the mean of 2, 4, 6 and 8.',5,'Sum divided by count: 20/4.')
    yield mc('vectors','Which pair is linearly dependent?',['(1,0),(0,1)','(1,2),(2,4)','(1,1),(1,-1)','(0,1),(2,0)'],1,'The second vector is twice the first.')
    yield nat('matrix','What is the rank of a 3 by 3 identity matrix?',3,'All three columns are independent.')
    yield nat('eigen','What is the largest eigenvalue of diag(2,5)?',5,'A diagonal matrix has diagonal entries as eigenvalues.')
    yield nat('limits','What is the derivative of x^3 at x=2?',12,'3x²=12.')
    yield nat('opt','At what x is x²−6x+10 minimized?',3,'Derivative 2x−6 vanishes at x=3; curvature positive.')
    yield nat('python','What is len([1,2,3]) in Python?',3,'The list contains three entries.')
    yield mc('structures','Which structure is LIFO?',['Queue','Stack','Graph','Hash table'],1,'Last in, first out defines a stack.')
    yield nat('sort','Worst-case comparisons for linear search in a 20-item array?',20,'A failed search examines every element.')
    yield nat('graphs','How many edges are in a tree with 8 vertices?',7,'A tree with n vertices has n−1 edges.')
    yield mc('rel','Which SQL clause filters groups after aggregation?',['WHERE','HAVING','ORDER BY','SELECT'],1,'HAVING filters aggregated groups.')
    yield mc('warehouse','Which structure commonly accelerates lookup?',['Index','Duplicate column','Unsorted log only','Null value'],0,'Indexes provide efficient access paths.')
    yield nat('reg','For y=2x+1, predict y when x=4.',9,'Substitution gives 9.')
    yield mc('classify','Which model makes predictions using nearby training points?',['PCA','KNN','SVD','K-means'],1,'K nearest neighbors votes using nearby labeled points.')
    yield nat('validation','In 5-fold cross validation, how many folds train each run?',4,'One fold is held out and four train.')
    yield nat('nn','What is ReLU(-3)?',0,'ReLU(x)=max(0,x).')
    yield mc('cluster','Which method finds orthogonal directions of maximum variance?',['PCA','KNN','Logistic regression','Naive Bayes'],0,'PCA finds principal variance directions.')
    yield mc('logic','What is equivalent to NOT (A AND B)?',['NOT A AND NOT B','NOT A OR NOT B','A OR B','A AND B'],1,'De Morgan law.')
    yield nat('uncertainty','Independent events have probabilities 0.4 and 0.5. Find their joint probability.',0.2,'Multiply independent probabilities.')
    yield mc('verbal','Choose the grammatically correct sentence.',['She go home.','She goes home.','She going home.','She gone home.'],1,'Third-person singular present takes goes.')
    yield nat('quant','What is 15 percent of 240?',36,'0.15 × 240=36.')
    yield nat('analytical','Find the next term: 3, 6, 12, 24, ...',48,'Each term doubles.')
    yield nat('spatial','How many faces does a cube have?',6,'Three pairs of opposite faces.')

def score(q,answer):
    if answer is None or answer=='' or answer==[]: return False,False,0.0
    correct=False
    if q['type']=='MCQ': correct=type(answer)==int and answer==q['answer']
    elif q['type']=='MSQ': correct=isinstance(answer,list) and all(type(v)==int for v in answer) and len(answer)==len(set(answer)) and set(answer)==set(q['answer'])
    else:
        try: correct=not isinstance(answer,bool) and isfinite(float(answer)) and abs(float(answer)-q['answer'])<=q['tolerance']
        except (ValueError,TypeError,OverflowError): pass
    return True,correct,float(q['marks'] if correct else -q['marks']/3 if q['type']=='MCQ' else 0)
