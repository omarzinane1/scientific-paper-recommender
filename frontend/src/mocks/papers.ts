export interface MockPaper {
  id: string
  title: string
  abstract: string
  authors: string[]
  categories: string[]
  published_at: string
  source_url: string
  popularity: number
}

/**
 * Catalogue de démonstration. Les identifiants et titres correspondent à des
 * articles publics bien connus. Les résumés sont des paraphrases courtes, pas
 * les résumés officiels. Le badge mock-v1 de l'interface le rappelle.
 */
export const MOCK_PAPERS: MockPaper[] = [
  {
    id: '1706.03762',
    title: 'Attention Is All You Need',
    abstract:
      'The dominant sequence transduction models rely on recurrent or convolutional networks. This work proposes the Transformer, an architecture based solely on attention mechanisms. Experiments on machine translation show better quality with more parallelization and less training time.',
    authors: [
      'A. Vaswani',
      'N. Shazeer',
      'N. Parmar',
      'J. Uszkoreit',
      'L. Jones',
      'A. Gomez',
      'L. Kaiser',
      'I. Polosukhin',
    ],
    categories: ['cs.CL', 'cs.LG'],
    published_at: '2017-06-12',
    source_url: 'https://arxiv.org/abs/1706.03762',
    popularity: 980,
  },
  {
    id: '1810.04805',
    title:
      'BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding',
    abstract:
      'BERT pre-trains deep bidirectional representations from unlabeled text by jointly conditioning on left and right context. Fine-tuning with one additional output layer reaches strong results on eleven natural language processing tasks.',
    authors: ['J. Devlin', 'M. Chang', 'K. Lee', 'K. Toutanova'],
    categories: ['cs.CL'],
    published_at: '2018-10-11',
    source_url: 'https://arxiv.org/abs/1810.04805',
    popularity: 940,
  },
  {
    id: '1512.03385',
    title: 'Deep Residual Learning for Image Recognition',
    abstract:
      'Deeper neural networks are harder to train. This paper presents a residual learning framework that reformulates layers as learning residual functions with reference to the layer inputs. Residual networks are easier to optimize and gain accuracy from increased depth.',
    authors: ['K. He', 'X. Zhang', 'S. Ren', 'J. Sun'],
    categories: ['cs.CV'],
    published_at: '2015-12-10',
    source_url: 'https://arxiv.org/abs/1512.03385',
    popularity: 870,
  },
  {
    id: '1412.6980',
    title: 'Adam: A Method for Stochastic Optimization',
    abstract:
      'Adam is a first-order gradient-based optimization algorithm for stochastic objective functions. It computes adaptive learning rates from estimates of the first and second moments of the gradients and is straightforward to implement.',
    authors: ['D. P. Kingma', 'J. Ba'],
    categories: ['cs.LG'],
    published_at: '2014-12-22',
    source_url: 'https://arxiv.org/abs/1412.6980',
    popularity: 760,
  },
  {
    id: '1406.2661',
    title: 'Generative Adversarial Networks',
    abstract:
      'This framework estimates generative models through an adversarial process. A generative model captures the data distribution while a discriminative model estimates whether a sample came from the training data or the generator.',
    authors: [
      'I. Goodfellow',
      'J. Pouget-Abadie',
      'M. Mirza',
      'B. Xu',
      'D. Warde-Farley',
      'S. Ozair',
      'A. Courville',
      'Y. Bengio',
    ],
    categories: ['cs.LG'],
    published_at: '2014-06-10',
    source_url: 'https://arxiv.org/abs/1406.2661',
    popularity: 720,
  },
  {
    id: '2005.14165',
    title: 'Language Models are Few-Shot Learners',
    abstract:
      'Scaling up language models greatly improves task-agnostic, few-shot performance. GPT-3, an autoregressive model with 175 billion parameters, reaches strong results on many NLP tasks without fine-tuning, using only a few demonstrations.',
    authors: ['T. B. Brown et al.'],
    categories: ['cs.CL'],
    published_at: '2020-05-28',
    source_url: 'https://arxiv.org/abs/2005.14165',
    popularity: 690,
  },
  {
    id: '2006.11239',
    title: 'Denoising Diffusion Probabilistic Models',
    abstract:
      'This paper presents high quality image synthesis with diffusion probabilistic models. The approach trains a model to reverse a gradual noising process and connects the objective to denoising score matching.',
    authors: ['J. Ho', 'A. Jain', 'P. Abbeel'],
    categories: ['cs.LG'],
    published_at: '2020-06-19',
    source_url: 'https://arxiv.org/abs/2006.11239',
    popularity: 610,
  },
  {
    id: '2304.02643',
    title: 'Segment Anything',
    abstract:
      'The Segment Anything project introduces a task, model, and dataset for image segmentation. The model is promptable and transfers zero-shot to new image distributions and tasks.',
    authors: [
      'A. Kirillov',
      'E. Mintun',
      'N. Ravi',
      'H. Mao',
      'C. Rolland',
      'L. Gustafson',
      'T. Xiao',
      'S. Whitehead',
      'A. C. Berg',
      'W.-Y. Lo',
      'P. Dollár',
      'R. Girshick',
    ],
    categories: ['cs.CV'],
    published_at: '2023-04-05',
    source_url: 'https://arxiv.org/abs/2304.02643',
    popularity: 580,
  },
  {
    id: '2307.09288',
    title: 'Llama 2: Open Foundation and Fine-Tuned Chat Models',
    abstract:
      'Llama 2 is a collection of pretrained and fine-tuned large language models ranging from 7 to 70 billion parameters. The fine-tuned models are optimized for dialogue and perform strongly on open chat benchmarks.',
    authors: ['H. Touvron et al.'],
    categories: ['cs.CL'],
    published_at: '2023-07-18',
    source_url: 'https://arxiv.org/abs/2307.09288',
    popularity: 560,
  },
  {
    id: '2010.11929',
    title:
      'An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale',
    abstract:
      'A pure transformer applied directly to sequences of image patches performs well on image classification. The Vision Transformer reaches excellent results when pre-trained on large datasets and transferred to multiple benchmarks.',
    authors: ['A. Dosovitskiy et al.'],
    categories: ['cs.CV'],
    published_at: '2020-10-22',
    source_url: 'https://arxiv.org/abs/2010.11929',
    popularity: 530,
  },
  {
    id: '2312.00752',
    title: 'Mamba: Linear-Time Sequence Modeling with Selective State Spaces',
    abstract:
      'Mamba is a selective state space model with linear-time sequence modeling. Input-dependent selection mechanisms let the architecture match or exceed Transformer performance on several language and genomics tasks.',
    authors: ['A. Gu', 'T. Dao'],
    categories: ['cs.LG'],
    published_at: '2023-12-01',
    source_url: 'https://arxiv.org/abs/2312.00752',
    popularity: 480,
  },
  {
    id: '2201.11903',
    title:
      'Chain-of-Thought Prompting Elicits Reasoning in Large Language Models',
    abstract:
      'Generating a chain of thought, a series of intermediate reasoning steps, improves the reasoning ability of large language models. The approach helps on arithmetic, commonsense, and symbolic reasoning tasks.',
    authors: [
      'J. Wei',
      'X. Wang',
      'D. Schuurmans',
      'M. Bosma',
      'B. Ichter',
      'F. Xia',
      'E. Chi',
      'Q. Le',
      'D. Zhou',
    ],
    categories: ['cs.CL'],
    published_at: '2022-01-28',
    source_url: 'https://arxiv.org/abs/2201.11903',
    popularity: 470,
  },
  {
    id: '2106.09685',
    title: 'LoRA: Low-Rank Adaptation of Large Language Models',
    abstract:
      'Low-Rank Adaptation freezes pre-trained model weights and injects trainable rank decomposition matrices into each layer. The method greatly reduces trainable parameters while maintaining model quality.',
    authors: [
      'E. J. Hu',
      'Y. Shen',
      'P. Wallis',
      'Z. Allen-Zhu',
      'Y. Li',
      'S. Wang',
      'L. Wang',
      'W. Chen',
    ],
    categories: ['cs.CL', 'cs.LG'],
    published_at: '2021-06-17',
    source_url: 'https://arxiv.org/abs/2106.09685',
    popularity: 450,
  },
  {
    id: '2005.11401',
    title:
      'Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks',
    abstract:
      'Retrieval-augmented generation combines a pre-trained sequence-to-sequence model with a dense vector index of Wikipedia. The approach improves performance on knowledge-intensive tasks by separating parametric and non-parametric memory.',
    authors: ['P. Lewis et al.'],
    categories: ['cs.CL'],
    published_at: '2020-05-22',
    source_url: 'https://arxiv.org/abs/2005.11401',
    popularity: 440,
  },
  {
    id: '2303.08774',
    title: 'GPT-4 Technical Report',
    abstract:
      'GPT-4 is a large-scale multimodal model that accepts image and text inputs and produces text outputs. The report describes its development and evaluates performance on professional and academic benchmarks.',
    authors: ['OpenAI'],
    categories: ['cs.CL', 'cs.AI'],
    published_at: '2023-03-15',
    source_url: 'https://arxiv.org/abs/2303.08774',
    popularity: 430,
  },
  {
    id: '1812.08434',
    title: 'Graph Neural Networks: A Review of Methods and Applications',
    abstract:
      'This survey reviews graph neural networks for graph-structured data. It covers propagation, sampling, and pooling, and discusses applications in natural language processing, computer vision, and recommender systems.',
    authors: [
      'J. Zhou',
      'G. Cui',
      'S. Hu',
      'Z. Zhang',
      'C. Yang',
      'Z. Liu',
      'L. Wang',
      'C. Li',
      'M. Sun',
    ],
    categories: ['cs.LG'],
    published_at: '2018-12-20',
    source_url: 'https://arxiv.org/abs/1812.08434',
    popularity: 410,
  },
  {
    id: '2308.11432',
    title: 'A Survey on Large Language Model based Autonomous Agents',
    abstract:
      'This survey organizes autonomous agents powered by large language models around profile, memory, planning, and action modules. It reviews evaluation strategies and applications.',
    authors: [
      'L. Wang',
      'C. Ma',
      'X. Feng',
      'Z. Zhang',
      'H. Yang',
      'J. Zhang',
      'Z. Chen',
      'J. Tang',
      'X. Chen',
      'Y. Lin',
      'W. X. Zhao',
      'Z. Wei',
      'J.-R. Wen',
    ],
    categories: ['cs.AI'],
    published_at: '2023-08-22',
    source_url: 'https://arxiv.org/abs/2308.11432',
    popularity: 390,
  },
  {
    id: '2305.18290',
    title:
      'Direct Preference Optimization: Your Language Model is Secretly a Reward Model',
    abstract:
      'Direct Preference Optimization fine-tunes language models to align with human preferences using a classification loss. The approach avoids a separate reward model and a reinforcement learning loop.',
    authors: [
      'R. Rafailov',
      'A. Sharma',
      'E. Mitchell',
      'S. Ermon',
      'C. D. Manning',
      'C. Finn',
    ],
    categories: ['cs.LG', 'cs.CL'],
    published_at: '2023-05-29',
    source_url: 'https://arxiv.org/abs/2305.18290',
    popularity: 380,
  },
  {
    id: '2305.14314',
    title: 'QLoRA: Efficient Finetuning of Quantized LLMs',
    abstract:
      'QLoRA reduces memory usage enough to finetune large language models on a single GPU. The method combines quantization with low-rank adapters while preserving performance.',
    authors: ['T. Dettmers', 'A. Pagnoni', 'A. Holtzman', 'L. Zettlemoyer'],
    categories: ['cs.LG'],
    published_at: '2023-05-23',
    source_url: 'https://arxiv.org/abs/2305.14314',
    popularity: 370,
  },
  {
    id: '2303.12712',
    title:
      'Sparks of Artificial General Intelligence: Early experiments with GPT-4',
    abstract:
      'This work investigates GPT-4 across mathematics, coding, vision, medicine, law, and psychology. The results suggest a range of emerging abilities while documenting limitations and failure modes.',
    authors: ['S. Bubeck et al.'],
    categories: ['cs.AI', 'cs.CL'],
    published_at: '2023-03-22',
    source_url: 'https://arxiv.org/abs/2303.12712',
    popularity: 360,
  },
  {
    id: '2304.08485',
    title: 'Visual Instruction Tuning',
    abstract:
      'LLaVA is a large multimodal model for visual instruction following. It combines a vision encoder with a language model and is trained on instruction-following data generated from images and text.',
    authors: ['H. Liu', 'C. Li', 'Q. Wu', 'Y. J. Lee'],
    categories: ['cs.CV', 'cs.CL'],
    published_at: '2023-04-17',
    source_url: 'https://arxiv.org/abs/2304.08485',
    popularity: 350,
  },
  {
    id: '1708.05031',
    title: 'Neural Collaborative Filtering',
    abstract:
      'Neural Collaborative Filtering replaces the inner product in matrix factorization with a neural architecture that learns arbitrary functions from user and item latent features. Experiments show improved recommendation performance over strong baselines.',
    authors: ['X. He', 'L. Liao', 'H. Zhang', 'L. Nie', 'X. Hu', 'T.-S. Chua'],
    categories: ['cs.IR'],
    published_at: '2017-08-17',
    source_url: 'https://arxiv.org/abs/1708.05031',
    popularity: 340,
  },
  {
    id: '1606.07792',
    title: 'Wide & Deep Learning for Recommender Systems',
    abstract:
      'Wide & Deep learning jointly trains a wide linear model and a deep neural network for recommender systems. The model combines memorization and generalization in a single system.',
    authors: ['H.-T. Cheng et al.'],
    categories: ['cs.IR'],
    published_at: '2016-06-24',
    source_url: 'https://arxiv.org/abs/1606.07792',
    popularity: 330,
  },
  {
    id: '1808.09781',
    title: 'Self-Attentive Sequential Recommendation',
    abstract:
      'SASRec is a self-attention based sequential model for recommendation. It captures item-item transitions and adapts to the length of user interaction histories.',
    authors: ['W.-C. Kang', 'J. McAuley'],
    categories: ['cs.IR'],
    published_at: '2018-08-29',
    source_url: 'https://arxiv.org/abs/1808.09781',
    popularity: 320,
  },
  {
    id: '1205.2618',
    title: 'BPR: Bayesian Personalized Ranking from Implicit Feedback',
    abstract:
      'This paper presents a generic optimization criterion for personalized ranking from implicit feedback. The Bayesian formulation uses pairwise preferences and applies to matrix factorization and adaptive k-nearest-neighbor models.',
    authors: [
      'S. Rendle',
      'C. Freudenthaler',
      'Z. Gantner',
      'L. Schmidt-Thieme',
    ],
    categories: ['cs.IR'],
    published_at: '2012-05-11',
    source_url: 'https://arxiv.org/abs/1205.2618',
    popularity: 300,
  },
  {
    id: '1707.07435',
    title:
      'Deep Learning based Recommender System: A Survey and New Perspectives',
    abstract:
      'This survey reviews deep learning based recommender systems. It covers neural building blocks, compares deep recommendation models, and outlines open challenges and future directions.',
    authors: ['S. Zhang', 'L. Yao', 'A. Sun', 'Y. Tay'],
    categories: ['cs.IR'],
    published_at: '2017-07-24',
    source_url: 'https://arxiv.org/abs/1707.07435',
    popularity: 290,
  },
]
