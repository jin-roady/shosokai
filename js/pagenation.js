const contents = document.querySelector('.contents');
const redrawItems = document.querySelectorAll('.contents > div');

const totalItems = document.querySelector('.total-counter');
const pageCounter = document.querySelector('.page-counter');
const prevBtn = document.querySelector('.prev');
const nextBtn = document.querySelector('.next');
const count = 10;

let totalStep;
let currentStep;
let indexStart;
let indexEnd;

// class付付与・削除
function prevBtnActive() {
  prevBtn.classList.remove('disable');
}
function prevBtnDisable() {
  prevBtn.classList.add('disable');
}
function nextBtnActive() {
  nextBtn.classList.remove('disable');
}
function nextBtnDisable() {
  nextBtn.classList.add('disable');
}

// ページ数を算出
function splitPage( currentStepUpdate ) {
  totalStep = Math.ceil(redrawItems.length / count);
  if( currentStepUpdate === undefined || currentStep === 1 ) {
    currentStep = 1;
    if( redrawItems.length <= count) {
      prevBtnDisable();
      nextBtnDisable();
    } else {
      prevBtnDisable();
      nextBtnActive();
    }
  } else if( currentStepUpdate === totalStep ) {
    prevBtnActive();
    nextBtnDisable();
  } else {
    currentStep = currentStepUpdate;
    prevBtnActive();
    nextBtnActive();
  }
  totalItems.textContent = currentStep + '/' + totalStep;
  redraw( redrawItems.length, totalStep, currentStep, count );
}

// DOMの描画
function redraw( total, totalStep, currentStep, count ) {
  indexStart = currentStep * count - count;
  indexEnd = currentStep * count - 1;
  let indexArray = [];
  for( let i = indexStart; i < indexEnd + 1; i++ ) {
    indexArray.push(i);
  }
  while( contents.lastChild ) {
    contents.lastChild.remove();
  }
  redrawItems.forEach(( item, index ) => {
    if(indexArray.indexOf(index) != -1) {
      contents.appendChild(item);
    }
  });
}

// ページカウンターの作成
function createPageCounter() {
  for( let i = 1; i < Math.ceil(redrawItems.length / count) + 1; i++ ) {
    let countList = document.createElement('li');
    countList.setAttribute('data-counter-id', i);
    countList.classList.add('page-number');
    countList.textContent = i;
    pageCounter.appendChild(countList);
  }
}

// イベント処理
prevBtn.addEventListener('click', () => {
  splitPage( currentStep -= 1);
});
nextBtn.addEventListener('click', () => {
  splitPage( currentStep += 1);
});

// DOMの構築が完了したタイミングでページネーション発火
window.addEventListener('DOMContentLoaded', () => {
  splitPage();
  createPageCounter();
  document.querySelectorAll('.page-number').forEach((element) => {
    element.addEventListener('click', function() {
      currentStep = Number(element.getAttribute('data-counter-id'));
      splitPage(currentStep);
    })
  });
});