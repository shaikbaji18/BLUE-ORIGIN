"""
Questions Data Generator for KORLANCE Online Examination Platform
Generates 50 unique questions for each of the 20 domains:
- 15 Easy
- 25 Medium
- 10 Hard
Total: 1,000 domain-specific, technically accurate MCQs.
"""

def generate_all_questions(domain_slug):
    """
    Returns 50 unique questions for the given domain_slug.
    """
    generator_func = DOMAIN_GENERATORS.get(domain_slug)
    if generator_func:
        questions = generator_func()
        assert len(questions) == 50, f"Domain {domain_slug} produced {len(questions)} instead of 50"
        return questions
    else:
        raise ValueError(f"Unknown domain slug: {domain_slug}")

# Helper to format question dict
def q(text, a, b, c, d, ans, diff):
    return {
        'text': text,
        'a': a,
        'b': b,
        'c': c,
        'd': d,
        'ans': ans,
        'diff': diff
    }

# ==================== 1. AI & ML ====================
def get_aiml_questions():
    qs = []
    # 15 Easy
    easy_data = [
        ("Which of the following is considered a supervised learning task?", "K-Means Clustering", "Linear Regression", "Principal Component Analysis", "Apriori Algorithm", "B"),
        ("What does the acronym 'CNN' commonly stand for in deep learning?", "Connected Neural Node", "Convolutional Neural Network", "Centralized Network Node", "Categorical Neural Net", "B"),
        ("In machine learning, what is the term used for the input variables used to make predictions?", "Outputs", "Targets", "Features", "Residuals", "C"),
        ("Which activation function squashes its input values to a range strictly between 0 and 1?", "ReLU", "Leaky ReLU", "Sigmoid", "Tanh", "C"),
        ("What is the primary purpose of a validation dataset during model training?", "To train model weights directly", "To tune hyperparameters and prevent overfitting", "To replace the training set entirely", "To provide final production inference", "B"),
        ("Which evaluation metric is defined as the ratio of true positives to all actual positive instances?", "Precision", "Recall (Sensitivity)", "Specificity", "F1-Score", "B"),
        ("What problem occurs when a machine learning model performs exceptionally well on training data but poorly on unseen test data?", "Underfitting", "Overfitting", "Data Drift", "Convergence", "B"),
        ("Which of the following algorithms is based on Bayes' theorem of conditional probability?", "Naive Bayes", "Support Vector Machines", "Decision Trees", "K-Nearest Neighbors", "A"),
        ("What does the 'K' represent in the K-Nearest Neighbors (KNN) algorithm?", "Number of features", "Number of clusters to form", "Number of nearest data points to vote", "Number of training iterations", "C"),
        ("In neural networks, what is the process of adjusting weights using the gradient of the loss function called?", "Forward Propagation", "Backpropagation", "Data Augmentation", "Dropout", "B"),
        ("Which loss function is most commonly used for binary classification tasks?", "Mean Squared Error", "Binary Cross-Entropy", "Mean Absolute Error", "Huber Loss", "B"),
        ("What type of learning relies on reward and penalty feedback signals rather than labeled pairs?", "Supervised Learning", "Unsupervised Learning", "Reinforcement Learning", "Semi-supervised Learning", "C"),
        ("Which algorithm is an ensemble method that builds multiple decision trees using bootstrap aggregating (bagging)?", "Random Forest", "Linear Regression", "K-Means", "Logistic Regression", "A"),
        ("What is the main purpose of the ReLU activation function?", "To introduce non-linearity while mitigating vanishing gradients", "To ensure outputs sum to 1", "To scale values between -1 and 1", "To perform matrix inversion", "A"),
        ("Which term describes the average squared difference between estimated values and actual values?", "Mean Absolute Error", "Mean Squared Error (MSE)", "R-squared", "Cosine Similarity", "B"),
    ]
    for item in easy_data:
        qs.append(q(item[0], item[1], item[2], item[3], item[4], item[5], "Easy"))

    # 25 Medium
    medium_data = [
        ("What technique randomly deactivates a fraction of neurons during training to reduce overfitting?", "Batch Normalization", "Weight Decay", "Dropout", "Early Stopping", "C"),
        ("In the context of gradient descent, what does the learning rate hyperparameter control?", "The number of hidden layers", "The step size taken towards the minimum of the loss function", "The batch size of the dataset", "The ratio of training to testing data", "B"),
        ("Which metric represents the harmonic mean of precision and recall?", "Accuracy", "F1-Score", "AUC-ROC", "Matthew's Correlation Coefficient", "B"),
        ("What is the primary difference between L1 (Lasso) and L2 (Ridge) regularization?", "L1 penalizes sum of squared weights; L2 penalizes absolute weights", "L1 can drive coefficients to absolute zero; L2 shrinks weights close to zero", "L2 causes feature selection; L1 does not", "L1 is only used in unsupervised learning", "B"),
        ("What core mechanism allows Transformer models to dynamically weight the importance of different tokens in a sequence?", "Recurrent Gates", "Self-Attention Mechanism", "Max Pooling", "Convolutional Filters", "B"),
        ("What is the vanishing gradient problem primarily caused by in deep neural networks?", "Very large learning rates causing divergence", "Repeated multiplication of small derivatives in deep layers using saturating activations", "Excessive dropout percentage", "Insufficient training samples", "B"),
        ("In Support Vector Machines (SVM), what is the purpose of the 'kernel trick'?", "To normalize feature scales", "To map non-linearly separable data into higher-dimensional space", "To remove outliers from the training set", "To speed up matrix multiplication", "B"),
        ("Which optimization algorithm combines the advantages of AdaGrad and RMSProp with momentum?", "SGD", "Adam (Adaptive Moment Estimation)", "Mini-batch Gradient Descent", "Newton-Raphson", "B"),
        ("What does an ROC curve plot?", "Precision vs Recall", "True Positive Rate vs False Positive Rate", "Accuracy vs Loss", "Bias vs Variance", "B"),
        ("Which clustering algorithm does NOT require specifying the number of clusters 'K' beforehand and handles arbitrary shapes?", "K-Means", "Gaussian Mixture Models", "DBSCAN", "K-Medoids", "C"),
        ("What is the primary advantage of Batch Normalization in deep neural networks?", "Reduces the number of parameters to zero", "Stabilizes internal covariate shift and allows higher learning rates", "Eliminates the need for training labels", "Guarantees zero generalization error", "B"),
        ("In NLP, what is the role of Word2Vec?", "To tokenize text into characters", "To map words into dense vector representations capturing semantic meaning", "To compute grammatical parse trees", "To perform rule-based sentiment tagging", "B"),
        ("What does the 'temperature' parameter control in generative language model sampling?", "The physical hardware temperature", "The randomness and entropy of next-token probability distribution", "The context window length", "The training step count", "B"),
        ("Which technique artificially expands the training dataset by applying transformations like rotation, flipping, and scaling?", "Feature Scaling", "Data Augmentation", "Dimensionality Reduction", "One-Hot Encoding", "B"),
        ("What is the primary architectural advantage of ResNet (Residual Networks)?", "Skip/residual connections allowing gradients to flow unimpeded through ultra-deep networks", "Replacing all convolutions with dense layers", "Eliminating all activation functions", "Using recurrent feedback loops", "A"),
        ("In decision trees, what does 'Entropy' measure?", "The depth of the tree", "The degree of impurity or randomness in a set of samples", "The execution time of a split", "The correlation between features", "B"),
        ("What is the key characteristic of an Autoencoder neural network?", "Predicts categorical class labels from text", "Learns efficient compressed representations (latent code) by reconstructing its inputs", "Generates synthetic images using a discriminator adversary", "Performs reinforcement policy optimization", "B"),
        ("What is the fundamental difference between Bagging and Boosting?", "Bagging trains models sequentially; Boosting trains them independently in parallel", "Bagging trains models in parallel to reduce variance; Boosting trains sequentially to reduce bias", "Bagging uses decision trees while Boosting only uses neural networks", "There is no functional difference", "B"),
        ("What does a confusion matrix entry in the top-right cell (Row 0, Column 1) typically represent?", "True Positive (TP)", "False Positive (FP / Type I error)", "False Negative (FN / Type II error)", "True Negative (TN)", "B"),
        ("Which dimensionality reduction technique is non-linear and widely used for 2D/3D visualization of high-dimensional embeddings?", "PCA", "t-SNE (t-Distributed Stochastic Neighbor Embedding)", "Linear Discriminant Analysis", "SVD", "B"),
        ("In computer vision, what does a 2D Convolution operation compute across an image?", "The dot product between a receptive field and a learned kernel matrix", "The inverse Fourier transform", "The Euclidean distance between all pixels", "The histogram of colors", "A"),
        ("What is the main limitation of standard Recurrent Neural Networks (RNNs) that LSTMs and GRUs solve?", "Inability to process text", "Vanishing and exploding gradients over long-term temporal dependencies", "High inference latency on GPUs", "Requirement for fixed image resolutions", "B"),
        ("Which technique adjusts model parameters based on small subsets of training data rather than the entire dataset at once?", "Batch Gradient Descent", "Mini-Batch Gradient Descent", "Full Epoch Optimization", "Stochastic Hill Climbing", "B"),
        ("What is 'data leakage' in a machine learning pipeline?", "Unauthorized sharing of company data", "Information from the test/target dataset contaminating the training pipeline", "Memory leaks in GPU VRAM", "Dropping null values from the dataset", "B"),
        ("In XGBoost, what does the 'learning_rate' (shrinkage) hyperparameter do?", "Scales the contribution of each individual tree added to the ensemble", "Determines the maximum depth of every tree", "Sets the minimum child weight for leaf splits", "Defines the number of cross-validation folds", "A"),
    ]
    for item in medium_data:
        qs.append(q(item[0], item[1], item[2], item[3], item[4], item[5], "Medium"))

    # 10 Hard
    hard_data = [
        ("In Generative Adversarial Networks (GANs), what is the minimax objective function representing?", "The generator minimizes the probability that the discriminator correctly identifies fake samples while discriminator maximizes it", "Both generator and discriminator minimize classification accuracy", "The discriminator minimizes cross-entropy while generator maximizes MSE", "A reinforcement reward function based on Q-learning", "A"),
        ("What is the mathematical formulation of the Scaled Dot-Product Attention in the original Transformer paper?", "Attention(Q, K, V) = softmax(QK^T / sqrt(d_k)) * V", "Attention(Q, K, V) = sigmoid(Q * K * V)", "Attention(Q, K, V) = tanh(W_q Q + W_k K) * V", "Attention(Q, K, V) = relu(QK^T) * V", "A"),
        ("Which mathematical property ensures that the Gram matrix in kernel methods is valid according to Mercer's Theorem?", "It must be non-singular and diagonal", "It must be symmetric positive semi-definite", "It must have an orthogonal inverse", "Its determinant must equal zero", "B"),
        ("In weight initialization, what is the core premise of He (Kaiming) initialization compared to Xavier (Glorot)?", "He initialization accounts specifically for the rectification property of ReLU activations where half the units are zeroed", "He initialization sets all weights to identical non-zero constants", "Xavier initialization was designed for Gaussian Radial Basis networks", "He initialization assumes uniform distribution across [-1, 1]", "A"),
        ("What is the primary cause of 'Mode Collapse' in Generative Adversarial Networks?", "The discriminator becomes too weak and produces random classifications", "The generator discovers a limited set of outputs that easily fool the discriminator and repeats them constantly", "The learning rate of the discriminator is set to zero", "The generator exceeds memory capacity", "B"),
        ("In reinforcement learning, what does the Bellman Optimality Equation express for the state-value function V*(s)?", "The value of a state is the expected immediate reward plus the discounted optimal value of the successor state", "The policy is independent of future transitions", "The sum of all cumulative rewards without discounting", "The variance between actor and critic neural networks", "A"),
        ("What is the exact theoretical mechanism by which Low-Rank Adaptation (LoRA) reduces fine-tuning compute for LLMs?", "It freezes pre-trained weights and injects trainable rank-decomposition matrices A and B (W = W0 + B*A) into attention layers", "It quantizes all float32 weights to 1-bit integers", "It removes 50% of the transformer heads during inference", "It re-trains only the embedding layer", "A"),
        ("Why does Perplexity serve as an intrinsic evaluation metric for autoregressive language models?", "It is the exponential of the cross-entropy loss over the test corpus, measuring how surprised the model is by the next word", "It measures the speed of inference in tokens per millisecond", "It computes the BLEU score against human reference translations", "It quantifies memory allocation per layer", "A"),
        ("In diffusion probabilistic models (DDPMs), what occurs during the 'reverse diffusion' process?", "Gaussian noise is incrementally removed by a trained neural network predicting the noise residual at each timestep", "Random noise is progressively added to an image until pure entropy is reached", "Images are compressed into discrete latent Fourier tokens", "A discriminator classifies clean vs noisy images in one shot", "A"),
        ("What is the primary mathematical purpose of the Gumbel-Softmax distribution in neural networks?", "To allow backpropagation through discrete categorical sampling operations via a continuous differentiable relaxation", "To speed up convolutional matrix multiplications", "To eliminate batch normalization layers", "To enforce sparse L0 regularization", "A"),
    ]
    for item in hard_data:
        qs.append(q(item[0], item[1], item[2], item[3], item[4], item[5], "Hard"))

    return qs

# Let's write the remaining 19 domain generators systematically.
# We will create modular, structured functions for all 20 domains.

